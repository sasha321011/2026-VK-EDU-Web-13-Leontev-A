from django.contrib.postgres.search import SearchVector, SearchQuery, SearchRank
from django.db.models import Q
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.db.models import Sum
import jwt
import time
from django.conf import settings
from .models import Question, Tag, QuestionLike, AnswerLike
from .forms import AskForm, AnswerForm, QuestionLikeForm, AnswerLikeForm, CorrectAnswerForm
from .utils import paginate
from .tasks import (
    recalc_popular_tags,
    recalc_best_members,
    send_answer_email,
    publish_answer_to_centrifugo
)


def index(request):
    page = paginate(Question.objects.new(), request, 10)
    return render(request, 'questions/index.html', {
        'page': page,
        'questions': page.object_list,
    })


def hot(request):
    page = paginate(Question.objects.hot(), request, 10)
    return render(request, 'questions/hot.html', {
        'page': page,
        'questions': page.object_list,
    })


def tag(request, tag_name):
    tag_obj = get_object_or_404(Tag, name=tag_name)
    page = paginate(Question.objects.by_tag(tag_name), request, 10)
    return render(request, 'questions/tag.html', {
        'page': page,
        'questions': page.object_list,
        'tag': tag_obj,
    })


def question(request, question_id):
    q = get_object_or_404(Question, id=question_id)
    q.rating = q.likes.aggregate(s=Sum('value'))['s'] or 0

    answers = (q.answers
               .select_related('author')
               .annotate(rating=Sum('likes__value'))
               .all())
    page = paginate(answers, request, 5)

    if request.method == 'POST':
        if not request.user.is_authenticated:
            return redirect('login' + '?next=' + request.path)
        form = AnswerForm(request.POST)
        if form.is_valid():
            answer = form.save(commit=False)
            answer.author = request.user
            answer.question = q
            answer.save()

            recalc_best_members.delay()
            send_answer_email.delay(q.id)
            publish_answer_to_centrifugo.delay(q.id, {
                "id": answer.id,
                "text": answer.text,
                "author": request.user.username,
                "author_id": request.user.id,
                "rating": 0,
            })

            last_page = page.paginator.num_pages
            return redirect(f"{q.get_absolute_url()}?page={last_page}#answer-{answer.id}")
    else:
        form = AnswerForm()

    return render(request, 'questions/question.html', {
        'question': q,
        'page': page,
        'answers': page.object_list,
        'form': form,
    })


@login_required
def ask(request):
    if request.method == 'POST':
        form = AskForm(request.POST)
        if form.is_valid():
            form.instance.author = request.user
            question = form.save()
            
            Question.objects.filter(id=question.id).update(
                search_vector=SearchVector('title', 'text', config='russian')
            )

            recalc_popular_tags.delay()
            recalc_best_members.delay()

            return redirect('question', question_id=question.id)
    else:
        form = AskForm()

    return render(request, 'questions/ask.html', {
        'form': form,
    })


@require_POST
def question_like(request):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'auth_required'}, status=403)

    form = QuestionLikeForm(request.POST)
    if not form.is_valid():
        return JsonResponse({'error': form.errors}, status=400)

    form.save(request.user)
    rating = (QuestionLike.objects
              .filter(question_id=form.cleaned_data['object_id'])
              .aggregate(s=Sum('value'))['s'] or 0)

    recalc_best_members.delay()

    return JsonResponse({'rating': rating})


@require_POST
def answer_like(request):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'auth_required'}, status=403)

    form = AnswerLikeForm(request.POST)
    if not form.is_valid():
        return JsonResponse({'error': form.errors}, status=400)

    form.save(request.user)
    rating = (AnswerLike.objects
              .filter(answer_id=form.cleaned_data['object_id'])
              .aggregate(s=Sum('value'))['s'] or 0)

    recalc_best_members.delay()

    return JsonResponse({'rating': rating})


@require_POST
def mark_correct(request):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'auth_required'}, status=403)

    form = CorrectAnswerForm(request.POST)
    if not form.is_valid():
        return JsonResponse({'error': form.errors}, status=400)

    answer = form.cleaned_data['answer']
    question = answer.question

    if question.author != request.user:
        return JsonResponse({'error': 'not_author'}, status=403)

    question.answers.update(is_correct=False)
    answer.is_correct = True
    answer.save()

    recalc_best_members.delay()

    return JsonResponse({'ok': True, 'answer_id': answer.id})


def get_centrifugo_token(request):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'auth_required'}, status=403)

    payload = {
        "sub": str(request.user.id),
        "exp": int(time.time()) + 3600,
    }
    token = jwt.encode(payload, settings.CENTRIFUGO_TOKEN_SECRET, algorithm="HS256")
    return JsonResponse({'token': token})

def search_suggest(request):
    query = request.GET.get('q', '').strip()
    if len(query) < 2:
        return JsonResponse({'results': []})

    search_query = SearchQuery(query, config='russian')
    
    questions = Question.objects.filter(search_vector=search_query)[:5]

    results = [{"id": q.id, "title": q.title} for q in questions]
    return JsonResponse({'results': results})


def search_results(request):
    query = request.GET.get('q', '').strip()
    results = []
    
    if query:
        search_query = SearchQuery(query, config='russian')
        results = Question.objects.filter(search_vector=search_query)

    page = paginate(results, request, 10)
    return render(request, 'questions/search_results.html', {
        'page': page,
        'questions': page.object_list,
        'query': query,
    })