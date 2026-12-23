from django.urls import path
from .views import ChatbotView, ChatHistoryView, ChatbotTestView

urlpatterns = [
    # Main chatbot endpoint
    path('ask/', ChatbotView.as_view(), name='chatbot_ask'),
    
    # Chat history
    path('history/', ChatHistoryView.as_view(), name='chat_history'),
    
    # Test endpoint
    path('test/', ChatbotTestView.as_view(), name='chatbot_test'),
]
