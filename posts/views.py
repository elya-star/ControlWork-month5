from rest_framework import generics, permissions
from rest_framework.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404
from .models import Post, Comment
from .serializers import PostSerializer, PostListSerializer, CommentSerializer
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.reverse import reverse

class APIRootView(APIView):
    def get(self, request, format=None):
        return Response({
            'posts': reverse('post-list', request=request, format=format),
            'token_endpoints': {
                'obtain': '/api/token/',
                'refresh': '/api/token/refresh/',
                'verify': '/api/token/verify/'
            },
            'documentation': {
                'swagger': '/swagger/',
                'redoc': '/redoc/'
            }
        })
class PostListView(generics.ListCreateAPIView):
    def get_serializer_class(self):
        if self.request.method == 'GET':
            return PostListSerializer
        return PostSerializer
    
    def get_permissions(self):
        if self.request.method == 'POST':
            return [permissions.IsAuthenticated()]
        return [permissions.AllowAny()]
    
    def get_queryset(self):
        if self.request.user.is_authenticated:
            from django.db import models
            return Post.objects.filter(
                models.Q(is_published=True) | models.Q(author=self.request.user)
            )
        return Post.objects.filter(is_published=True)
    
    def perform_create(self, serializer):
        serializer.save()


class PostDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = PostSerializer
    
    def get_permissions(self):
        if self.request.method in ['PUT', 'DELETE']:
            return [permissions.IsAuthenticated()]
        return [permissions.AllowAny()]
    
    def get_queryset(self):
        if self.request.user.is_authenticated:
            from django.db import models
            return Post.objects.filter(
                models.Q(is_published=True) | models.Q(author=self.request.user)
            )
        return Post.objects.filter(is_published=True)
    
    def perform_update(self, serializer):
        post = self.get_object()
        if post.author != self.request.user:
            raise PermissionDenied("Только автор может редактировать пост")
        serializer.save()
    
    def perform_destroy(self, instance):
        if instance.author != self.request.user:
            raise PermissionDenied("Только автор может удалить пост")
        instance.delete()


class CommentListView(generics.ListCreateAPIView):
    serializer_class = CommentSerializer
    
    def get_permissions(self):
        if self.request.method == 'POST':
            return [permissions.IsAuthenticated()]
        return [permissions.AllowAny()]
    
    def get_queryset(self):
        post_id = self.kwargs.get('post_id')
        post = get_object_or_404(Post, id=post_id)
        
        if not post.is_published and post.author != self.request.user:
            return Comment.objects.none()
        return Comment.objects.filter(post=post, is_approved=True)
    
    def perform_create(self, serializer):
        post_id = self.kwargs.get('post_id')
        post = get_object_or_404(Post, id=post_id)
        
        if not post.is_published and post.author != self.request.user:
            raise PermissionDenied("Нельзя комментировать неопубликованный пост")
        
        serializer.context['post'] = post
        serializer.save()