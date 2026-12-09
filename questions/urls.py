from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('hot/', views.hot, name='hot'),
    path('tag/<str:tag_name>/', views.tag, name='tag'),
    path('question/<int:question_id>/', views.question, name='question'),
    path('ask/', views.ask, name='ask'),
    path('ajax/question/like/', views.question_like, name='question_like'),
    path('ajax/answer/like/', views.answer_like, name='answer_like'),
    path('ajax/answer/correct/', views.mark_correct, name='mark_correct'),
    path('centrifugo/token/', views.get_centrifugo_token, name='centrifugo_token'),
    path('search/suggest/', views.search_suggest, name='search_suggest'),
    path('search/', views.search_results, name='search_results'),
]
