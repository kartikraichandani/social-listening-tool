"""
Chatbot Views - API endpoints for AI chatbot
"""
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.utils import timezone
import logging
import uuid

from .context_retriever import ContextRetriever
from .web_searcher import WebSearcher
from .llm_handler import LLMHandler
from .models import ChatHistory

logger = logging.getLogger(__name__)


class ChatbotView(APIView):
    """
    Main chatbot endpoint - Chhattisgarh-specific Q&A with web search
    
    POST /chatbot/ask/
    Body: {
        "question": "What is the reason for poverty?",  # REQUIRED: Your question (auto-interpreted as Chhattisgarh)
        "keyword": "poverty",  # OPTIONAL: For database context (hashtag/topic)
        "session_id": "optional-session-uuid"  # OPTIONAL: For conversation history
    }
    
    Note: All questions are automatically interpreted as being about Chhattisgarh state.
    Example: "What is poverty?" → Answers about poverty in Chhattisgarh
    
    The chatbot will:
    1. Search the web for Chhattisgarh-specific information
    2. Optionally retrieve database sentiment/analytics if keyword provided
    3. Generate AI-powered answer focused on Chhattisgarh context
    """
    
    def post(self, request):
        try:
            # Get request data
            keyword = request.data.get('keyword')  # Optional now
            question = request.data.get('question')
            session_id = request.data.get('session_id', str(uuid.uuid4()))
            
            # Validation
            if not question:
                return Response({
                    "error": "question is required"
                }, status=status.HTTP_400_BAD_REQUEST)
            
            logger.info(f"Chatbot request: keyword={keyword}, question={question}")
            
            # Step 1: Search web based on the question (PRIMARY SOURCE)
            logger.info("Searching web for answer...")
            searcher = WebSearcher(keyword if keyword else question)
            web_context_formatted, web_results = searcher.search_for_answer(question)
            
            # Step 2: Optionally retrieve database context if keyword provided
            db_context_formatted = ""
            db_context_raw = {'data_summary': {'news_count': 0, 'tweet_count': 0, 'has_news_kpis': False, 'has_twitter_kpis': False}}
            
            if keyword:
                logger.info("Retrieving database context for keyword...")
                retriever = ContextRetriever(keyword)
                db_context_formatted, db_context_raw = retriever.format_context_for_llm()
            
            # Step 3: Generate LLM response
            logger.info("Generating AI response...")
            llm = LLMHandler()
            
            try:
                bot_response = llm.generate_response(
                    user_question=question,
                    database_context=db_context_formatted,
                    web_context=web_context_formatted
                )
            except Exception as llm_error:
                logger.warning(f"LLM generation failed: {llm_error}")
                # Fallback response
                bot_response = llm.generate_fallback_response(keyword)
            
            # Step 4: Save to chat history
            # Extract keyword from question if not provided
            save_keyword = keyword if keyword else question[:50]  # Use first 50 chars as keyword
            
            try:
                ChatHistory.objects.create(
                    keyword=save_keyword,
                    user_message=question,
                    bot_response=bot_response,
                    session_id=session_id
                )
            except Exception as db_error:
                # Don't lose the answer just because history couldn't be saved
                logger.warning(f"Could not save chat history: {db_error}")
            
            # Return response
            return Response({
                "question": question,
                "answer": bot_response,
                "context": {
                    "keyword": keyword if keyword else "N/A",
                    "news_count": db_context_raw['data_summary']['news_count'],
                    "tweet_count": db_context_raw['data_summary']['tweet_count'],
                    "has_kpis": db_context_raw['data_summary']['has_news_kpis'] or 
                               db_context_raw['data_summary']['has_twitter_kpis'],
                    "web_sources": len(web_results),
                    "source": "web_search" if not keyword else "web_and_database"
                },
                "session_id": session_id,
                "timestamp": timezone.now().isoformat()
            }, status=status.HTTP_200_OK)
        
        except Exception as e:
            logger.error(f"Chatbot error: {e}", exc_info=True)
            return Response({
                "error": "An error occurred processing your request",
                "details": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class ChatHistoryView(APIView):
    """
    Get chat history for a keyword or session
    
    GET /chatbot/history/?keyword=poverty
    GET /chatbot/history/?session_id=uuid-here
    """
    
    def get(self, request):
        keyword = request.query_params.get('keyword')
        session_id = request.query_params.get('session_id')
        limit = int(request.query_params.get('limit', 20))
        
        if not keyword and not session_id:
            return Response({
                "error": "Provide either 'keyword' or 'session_id' parameter"
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Query chat history
        if session_id:
            chats = ChatHistory.objects.filter(session_id=session_id)[:limit]
        else:
            chats = ChatHistory.objects.filter(keyword=keyword)[:limit]
        
        # Format response
        history = [{
            "keyword": chat.keyword,
            "question": chat.user_message,
            "answer": chat.bot_response,
            "timestamp": chat.created_at.isoformat(),
            "session_id": chat.session_id
        } for chat in chats]
        
        return Response({
            "total": len(history),
            "history": history
        }, status=status.HTTP_200_OK)


class ChatbotTestView(APIView):
    """
    Test endpoint to check chatbot components
    
    GET /chatbot/test/?keyword=farmers
    """
    
    def get(self, request):
        keyword = request.query_params.get('keyword', 'farmers')
        
        try:
            # Test database retrieval
            retriever = ContextRetriever(keyword)
            context = retriever.get_full_context()
            
            # Test web search
            searcher = WebSearcher(keyword)
            web_formatted, web_results = searcher.get_chhattisgarh_context()
            
            return Response({
                "status": "Chatbot components operational",
                "keyword": keyword,
                "database": {
                    "news_articles": context['data_summary']['news_count'],
                    "tweets": context['data_summary']['tweet_count'],
                    "news_kpis_available": context['data_summary']['has_news_kpis'],
                    "twitter_kpis_available": context['data_summary']['has_twitter_kpis']
                },
                "web_search": {
                    "results_found": len(web_results),
                    "chhattisgarh_filtered": True
                },
                "sample_web_results": web_results[:2] if web_results else []
            }, status=status.HTTP_200_OK)
        
        except Exception as e:
            return Response({
                "error": "Test failed",
                "details": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
