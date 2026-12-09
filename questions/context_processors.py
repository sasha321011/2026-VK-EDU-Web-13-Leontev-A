from django.core.cache import cache
from django.db.models import Count, Sum
from django.utils import timezone
from datetime import timedelta
from .models import Tag, Question, Answer
from django.contrib.auth.models import User
import jwt
import time
from django.conf import settings

def sidebar_data(request):
    popular_tags = cache.get("popular_tags")
    if popular_tags is None:
        three_months_ago = timezone.now() - timedelta(days=90)
        tags_qs = (Tag.objects
                   .filter(questions__created_at__gte=three_months_ago)
                   .annotate(questions_count=Count('questions'))
                   .order_by('-questions_count')[:10])
        popular_tags = [{"id": t.id, "name": t.name, "count": t.questions_count} for t in tags_qs]
        cache.set("popular_tags", popular_tags, 60 * 30)

    best_members = cache.get("best_members")
    if best_members is None:
        one_week_ago = timezone.now() - timedelta(days=7)
        
        q_ratings = (Question.objects
                     .filter(created_at__gte=one_week_ago)
                     .annotate(rating=Sum('likes__value'))
                     .values('author_id', 'rating'))
        
        a_ratings = (Answer.objects
                     .filter(created_at__gte=one_week_ago)
                     .annotate(rating=Sum('likes__value'))
                     .values('author_id', 'rating'))
        
        scores = {}
        for q in q_ratings:
            if q['author_id']:
                scores[q['author_id']] = scores.get(q['author_id'], 0) + (q['rating'] or 0)
        for a in a_ratings:
            if a['author_id']:
                scores[a['author_id']] = scores.get(a['author_id'], 0) + (a['rating'] or 0)
                
        top_ids = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:10]
        users = User.objects.in_bulk([uid for uid, _ in top_ids])
        
        best_members = []
        for uid, score in top_ids:
            if uid in users:
                best_members.append({"username": users[uid].username, "score": score})
                
        cache.set("best_members", best_members, 60 * 30)

    centrifugo_token = ""
    if request.user.is_authenticated:
        payload = {
            "sub": str(request.user.id),
            "exp": int(time.time()) + 3600,
        }
        centrifugo_token = jwt.encode(payload, settings.CENTRIFUGO_TOKEN_SECRET, algorithm="HS256")

    return {
        "popular_tags": popular_tags,
        "best_members": best_members,
        "centrifugo_token": centrifugo_token,
    }
