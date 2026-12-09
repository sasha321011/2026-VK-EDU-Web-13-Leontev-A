from celery import shared_task
from django.core.cache import cache
from django.db.models import Count, Sum
from django.utils import timezone
from datetime import timedelta
import requests
from django.conf import settings
from django.core.mail import send_mail

from .models import Tag, Question, Answer


@shared_task
def recalc_popular_tags():
    three_months_ago = timezone.now() - timedelta(days=90)
    
    tags = (Tag.objects
            .filter(questions__created_at__gte=three_months_ago)
            .annotate(questions_count=Count('questions'))
            .order_by('-questions_count')[:10])
    
    data = [{"id": t.id, "name": t.name, "count": t.questions_count} for t in tags]
    cache.set("popular_tags", data, 60 * 30)
    return len(data)


@shared_task
def recalc_best_members():
    one_week_ago = timezone.now() - timedelta(days=7)
    
    question_ratings = (Question.objects
                        .filter(created_at__gte=one_week_ago)
                        .annotate(rating=Sum('likes__value'))
                        .values('author_id', 'rating'))
    
    answer_ratings = (Answer.objects
                      .filter(created_at__gte=one_week_ago)
                      .annotate(rating=Sum('likes__value'))
                      .values('author_id', 'rating'))
    
    user_scores = {}
    for q in question_ratings:
        if q['author_id']:
            user_scores[q['author_id']] = user_scores.get(q['author_id'], 0) + (q['rating'] or 0)
            
    for a in answer_ratings:
        if a['author_id']:
            user_scores[a['author_id']] = user_scores.get(a['author_id'], 0) + (a['rating'] or 0)
            
    top_users = sorted(user_scores.items(), key=lambda x: x[1], reverse=True)[:10]
    
    from django.contrib.auth.models import User
    user_ids = [u[0] for u in top_users]
    users = User.objects.in_bulk(user_ids)
    
    result = []
    for uid, score in top_users:
        if uid in users:
            result.append({
                "id": uid,
                "username": users[uid].username,
                "score": score
            })
            
    cache.set("best_members", result, 60 * 30)
    return len(result)


@shared_task
def send_answer_email(question_id):
    try:
        question = Question.objects.select_related('author').get(id=question_id)
        if question.author.email:
            send_mail(
                subject="Новый ответ на ваш вопрос",
                message=f"На ваш вопрос '{question.title}' только что ответили!",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[question.author.email],
                fail_silently=False,
            )
    except Question.DoesNotExist:
        pass

@shared_task
def publish_answer_to_centrifugo(question_id, answer_data):
    url = f"{settings.CENTRIFUGO_API_URL}/publish"
    headers = {
        "X-API-Key": settings.CENTRIFUGO_API_KEY,
        "Content-Type": "application/json"
    }
    payload = {
        "channel": f"questions:{question_id}",
        "data": answer_data
    }
    try:
        requests.post(url, json=payload, headers=headers, timeout=5)
    except Exception as e:
        print(f"Centrifugo error: {e}")