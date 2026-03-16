from django.shortcuts import render

# Create your views here.
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Thread
from django.contrib.auth.models import User
from accounts.models import ZipelineApiKey

from .models import Thread, Message, CustomPrompt, CompanyContext
from rest_framework.parsers import JSONParser
from django.shortcuts import get_object_or_404
from .utils import count_tokens


class CreateThreadView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        token = request.headers.get("x-api-key")
        if not token:
            return Response({'error': 'x-api-key header missing'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            zp_obj = ZipelineApiKey.objects.get(api_key=token)
            # Check if API key has access to Chat integration
            if not zp_obj.has_integration_access('chat'):
                return Response(
                    {'error': 'API key does not have access to Chat integration'},
                    status=status.HTTP_403_FORBIDDEN
                )
        except ZipelineApiKey.DoesNotExist:
            return Response({'error': 'Invalid API key'}, status=status.HTTP_401_UNAUTHORIZED)
        thread = Thread.objects.create(user=zp_obj.user)
        return Response({"thread_id": str(thread.session_id)}, status=status.HTTP_201_CREATED)

    def delete(self, request):
        """
        DELETE endpoint to delete a thread by its session_id (provided via query param or body param 'thread_id').
        Requires x-api-key header.
        Responds 204 on successful delete.
        """
        token = request.headers.get("x-api-key")
        if not token:
            return Response({'error': 'x-api-key header missing'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            zp_obj = ZipelineApiKey.objects.get(api_key=token)
            # Check if API key has access to Chat integration
            if not zp_obj.has_integration_access('chat'):
                return Response(
                    {'error': 'API key does not have access to Chat integration'},
                    status=status.HTTP_403_FORBIDDEN
                )
        except ZipelineApiKey.DoesNotExist:
            return Response({'error': 'Invalid API key'}, status=status.HTTP_401_UNAUTHORIZED)

        # Accept thread_id (uuid) as query or body param
        thread_id = request.query_params.get("thread_id")
        if not thread_id:
            return Response({"error": "thread_id is required"}, status=status.HTTP_400_BAD_REQUEST)
        try:
            thread = Thread.objects.get(session_id=thread_id, user=zp_obj.user)
        except Thread.DoesNotExist:
            return Response({'error': 'Thread not found'}, status=status.HTTP_404_NOT_FOUND)
        thread.delete()
        return Response({"message": "Thread deleted successfully"}, status=status.HTTP_200_OK)


class MessageView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request, session_id):
        token = request.headers.get("x-api-key")
        if not token:
            return Response({'error': 'x-api-key header missing'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            zp_obj = ZipelineApiKey.objects.get(api_key=token)
            # Check if API key has access to Chat integration
            if not zp_obj.has_integration_access('chat'):
                return Response(
                    {'error': 'API key does not have access to Chat integration'},
                    status=status.HTTP_403_FORBIDDEN
                )
        except ZipelineApiKey.DoesNotExist:
            return Response({'error': 'Invalid API key'}, status=status.HTTP_401_UNAUTHORIZED)
        thread = get_object_or_404(Thread, session_id=session_id, user=zp_obj.user)

        # Get all messages for the thread in descending order of created_at
        messages = thread.messages.order_by('-created_at').all()
        serialized_messages = [
            {
                "id": message.id,
                "role": message.role,
                "content": message.content,
                "token_count": message.token_count,
                "input_tokens": message.input_tokens,
                "output_tokens": message.output_tokens,
                "thinking_tokens": message.thinking_tokens,
                "tool_call_tokens": message.tool_call_tokens,
                "total_tokens": message.total_tokens,
                "created_at": message.created_at,
            }
            for message in messages
        ]
        return Response({"messages": serialized_messages}, status=status.HTTP_200_OK)

    def post(self, request, session_id):
        """
        POST /sessions/{session_id}/messages
        Extracts session_id from URL and x-api-key from header.
        Expects JSON:
        {
            "role": "user" or "assistant",
            "content": "The text content of the message goes here.",
            "token_usage": {  // Optional: comprehensive token usage from LLM API
                "input_tokens": 100,
                "output_tokens": 50,
                "thinking_tokens": 20,  // Optional: for models with thinking
                "tool_call_tokens": 10   // Optional: tokens for tool calls
            }
        }
        Saves the message to the given thread for the user.
        """
        token = request.headers.get("x-api-key")
        if not token:
            return Response({'error': 'x-api-key header missing'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            zp_obj = ZipelineApiKey.objects.get(api_key=token)
            # Check if API key has access to Chat integration
            if not zp_obj.has_integration_access('chat'):
                return Response(
                    {'error': 'API key does not have access to Chat integration'},
                    status=status.HTTP_403_FORBIDDEN
                )
        except ZipelineApiKey.DoesNotExist:
            return Response({'error': 'Invalid API key'}, status=status.HTTP_401_UNAUTHORIZED)
        
        # Ensure thread exists and belongs to user
        thread = get_object_or_404(Thread, session_id=session_id, user=zp_obj.user)

        data = request.data
        role = data.get("role")
        content = data.get("content")
        token_usage = data.get("token_usage", {})

        if role not in ["user", "assistant"]:
            return Response({'error': 'Invalid role. Must be "user" or "assistant".'}, status=status.HTTP_400_BAD_REQUEST)
        if not content:
            return Response({'error': 'Content field is required.'}, status=status.HTTP_400_BAD_REQUEST)

        # Extract token usage data if provided, otherwise calculate from content
        input_tokens = token_usage.get("input_tokens")
        output_tokens = token_usage.get("output_tokens")
        thinking_tokens = token_usage.get("thinking_tokens")
        tool_call_tokens = token_usage.get("tool_call_tokens")
        
        # Calculate content-only token count (for backward compatibility)
        token_count = count_tokens(content)
        
        # If comprehensive token data is provided, use it
        # Otherwise, estimate based on content
        if input_tokens is not None or output_tokens is not None:
            # Use provided values, or estimate based on role
            if input_tokens is None and role == "user":
                input_tokens = token_count
            if output_tokens is None and role == "assistant":
                output_tokens = token_count
        else:
            # Fallback: estimate based on content and role
            if role == "user":
                input_tokens = token_count
                output_tokens = None
            else:  # assistant
                input_tokens = None
                output_tokens = token_count
        
        # Calculate total tokens
        total_tokens = None
        if any([input_tokens, output_tokens, thinking_tokens, tool_call_tokens]):
            total_tokens = sum(filter(None, [input_tokens, output_tokens, thinking_tokens, tool_call_tokens]))

        message = Message.objects.create(
            thread=thread,
            role=role,
            content=content,
            token_count=token_count,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            thinking_tokens=thinking_tokens,
            tool_call_tokens=tool_call_tokens,
            total_tokens=total_tokens
        )
        return Response({
            "id": message.id,
            "thread_id": str(thread.session_id),
            "role": message.role,
            "content": message.content,
            "token_count": message.token_count,
            "input_tokens": message.input_tokens,
            "output_tokens": message.output_tokens,
            "thinking_tokens": message.thinking_tokens,
            "tool_call_tokens": message.tool_call_tokens,
            "total_tokens": message.total_tokens,
            "created_at": message.created_at
        }, status=status.HTTP_201_CREATED)


        

class ListThreadsView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        token = request.headers.get("x-api-key")
        if not token:
            return Response({'error': 'x-api-key header missing'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            zp_obj = ZipelineApiKey.objects.get(api_key=token)
            # Check if API key has access to Chat integration
            if not zp_obj.has_integration_access('chat'):
                return Response(
                    {'error': 'API key does not have access to Chat integration'},
                    status=status.HTTP_403_FORBIDDEN
                )
        except ZipelineApiKey.DoesNotExist:
            return Response({'error': 'Invalid API key'}, status=status.HTTP_401_UNAUTHORIZED)

        threads = Thread.objects.filter(user=zp_obj.user)
        # For each thread, get the oldest first message content, or "" if no messages exist.
        thread_list = []
        for thread in threads:
            first_message_obj = thread.messages.order_by('created_at').first()
            first_message = first_message_obj.content if first_message_obj else ""
            thread_list.append({
                "thread_id": str(thread.session_id),
                "title": thread.title,
                "is_pinned": thread.is_pinned,
                "message": first_message,
                "created_at": thread.created_at,
                "updated_at": thread.updated_at,
            })
        return Response(thread_list, status=status.HTTP_200_OK)


class UpdateThreadView(APIView):
    """
    PATCH /api/chat/sessions/<uuid:session_id>/update/
    Update a thread's title and/or pinned status.
    Expects JSON (all fields optional, but at least one required):
    {
        "title": "New chat title",
        "is_pinned": true
    }
    """
    authentication_classes = []
    permission_classes = []

    def patch(self, request, session_id):
        token = request.headers.get("x-api-key")
        if not token:
            return Response({'error': 'x-api-key header missing'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            zp_obj = ZipelineApiKey.objects.get(api_key=token)
            # Check if API key has access to Chat integration
            if not zp_obj.has_integration_access('chat'):
                return Response(
                    {'error': 'API key does not have access to Chat integration'},
                    status=status.HTTP_403_FORBIDDEN
                )
        except ZipelineApiKey.DoesNotExist:
            return Response({'error': 'Invalid API key'}, status=status.HTTP_401_UNAUTHORIZED)

        thread = get_object_or_404(Thread, session_id=session_id, user=zp_obj.user)

        data = request.data
        title = data.get("title")
        is_pinned = data.get("is_pinned")

        # At least one field must be provided
        if title is None and is_pinned is None:
            return Response(
                {'error': 'At least one of "title" or "is_pinned" must be provided.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if title is not None:
            thread.title = title
        if is_pinned is not None:
            thread.is_pinned = is_pinned

        thread.save()

        return Response({
            "thread_id": str(thread.session_id),
            "title": thread.title,
            "is_pinned": thread.is_pinned,
            "updated_at": thread.updated_at,
        }, status=status.HTTP_200_OK)


class CustomPromptView(APIView):
    """
    GET  /api/chat/prompts/ - List all custom prompts for the user
    POST /api/chat/prompts/ - Create a new custom prompt
    """
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        token = request.headers.get("x-api-key")
        if not token:
            return Response({'error': 'x-api-key header missing'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            zp_obj = ZipelineApiKey.objects.get(api_key=token)
            if not zp_obj.has_integration_access('chat'):
                return Response(
                    {'error': 'API key does not have access to Chat integration'},
                    status=status.HTTP_403_FORBIDDEN
                )
        except ZipelineApiKey.DoesNotExist:
            return Response({'error': 'Invalid API key'}, status=status.HTTP_401_UNAUTHORIZED)

        prompts = CustomPrompt.objects.filter(user=zp_obj.user)
        prompt_list = [
            {
                "id": prompt.id,
                "title": prompt.title,
                "prompt": prompt.prompt,
                "created_at": prompt.created_at,
                "updated_at": prompt.updated_at,
            }
            for prompt in prompts
        ]
        return Response(prompt_list, status=status.HTTP_200_OK)

    def post(self, request):
        token = request.headers.get("x-api-key")
        if not token:
            return Response({'error': 'x-api-key header missing'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            zp_obj = ZipelineApiKey.objects.get(api_key=token)
            if not zp_obj.has_integration_access('chat'):
                return Response(
                    {'error': 'API key does not have access to Chat integration'},
                    status=status.HTTP_403_FORBIDDEN
                )
        except ZipelineApiKey.DoesNotExist:
            return Response({'error': 'Invalid API key'}, status=status.HTTP_401_UNAUTHORIZED)

        data = request.data
        title = data.get("title")
        prompt_text = data.get("prompt")

        if not title:
            return Response({'error': 'Title is required.'}, status=status.HTTP_400_BAD_REQUEST)
        if not prompt_text:
            return Response({'error': 'Prompt is required.'}, status=status.HTTP_400_BAD_REQUEST)

        prompt = CustomPrompt.objects.create(
            user=zp_obj.user,
            title=title,
            prompt=prompt_text,
        )
        return Response({
            "id": prompt.id,
            "title": prompt.title,
            "prompt": prompt.prompt,
            "created_at": prompt.created_at,
            "updated_at": prompt.updated_at,
        }, status=status.HTTP_201_CREATED)


class CustomPromptDetailView(APIView):
    """
    DELETE /api/chat/prompts/<int:pk>/ - Delete a custom prompt
    """
    authentication_classes = []
    permission_classes = []

    def delete(self, request, pk):
        token = request.headers.get("x-api-key")
        if not token:
            return Response({'error': 'x-api-key header missing'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            zp_obj = ZipelineApiKey.objects.get(api_key=token)
            if not zp_obj.has_integration_access('chat'):
                return Response(
                    {'error': 'API key does not have access to Chat integration'},
                    status=status.HTTP_403_FORBIDDEN
                )
        except ZipelineApiKey.DoesNotExist:
            return Response({'error': 'Invalid API key'}, status=status.HTTP_401_UNAUTHORIZED)

        prompt = get_object_or_404(CustomPrompt, pk=pk, user=zp_obj.user)
        prompt.delete()
        return Response({"message": "Custom prompt deleted successfully"}, status=status.HTTP_200_OK)


class CompanyContextView(APIView):
    """
    GET /api/chat/company-context/ - Retrieve the user's company context
    PUT /api/chat/company-context/ - Save/update the user's company context
    """
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        token = request.headers.get("x-api-key")
        if not token:
            return Response({'error': 'x-api-key header missing'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            zp_obj = ZipelineApiKey.objects.get(api_key=token)
            if not zp_obj.has_integration_access('chat'):
                return Response(
                    {'error': 'API key does not have access to Chat integration'},
                    status=status.HTTP_403_FORBIDDEN
                )
        except ZipelineApiKey.DoesNotExist:
            return Response({'error': 'Invalid API key'}, status=status.HTTP_401_UNAUTHORIZED)

        try:
            company_context = CompanyContext.objects.get(user=zp_obj.user)
            return Response({
                "context": company_context.context,
                "created_at": company_context.created_at,
                "updated_at": company_context.updated_at,
            }, status=status.HTTP_200_OK)
        except CompanyContext.DoesNotExist:
            return Response({
                "context": "",
                "created_at": None,
                "updated_at": None,
            }, status=status.HTTP_200_OK)

    def put(self, request):
        token = request.headers.get("x-api-key")
        if not token:
            return Response({'error': 'x-api-key header missing'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            zp_obj = ZipelineApiKey.objects.get(api_key=token)
            if not zp_obj.has_integration_access('chat'):
                return Response(
                    {'error': 'API key does not have access to Chat integration'},
                    status=status.HTTP_403_FORBIDDEN
                )
        except ZipelineApiKey.DoesNotExist:
            return Response({'error': 'Invalid API key'}, status=status.HTTP_401_UNAUTHORIZED)

        data = request.data
        context = data.get("context")

        if context is None:
            return Response({'error': 'Context field is required.'}, status=status.HTTP_400_BAD_REQUEST)

        company_context, created = CompanyContext.objects.update_or_create(
            user=zp_obj.user,
            defaults={"context": context},
        )
        return Response({
            "context": company_context.context,
            "created_at": company_context.created_at,
            "updated_at": company_context.updated_at,
        }, status=status.HTTP_200_OK)