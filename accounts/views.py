"""
Account views: Login, Signup, Callback, Logout, Profile.
Authentication is handled client-side via Supabase JS SDK.
Django receives the JWT token after successful auth.
"""
import json
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST, require_GET
from django.conf import settings
from accounts.models import UserProfile


def login_view(request):
    """Render login page with Supabase JS auth."""
    if request.session.get('supabase_token'):
        return redirect('quizzes:explore')
    
    context = {
        'supabase_url': settings.SUPABASE_URL,
        'supabase_anon_key': settings.SUPABASE_ANON_KEY,
    }
    return render(request, 'accounts/login.html', context)


def signup_view(request):
    """Render signup page with Supabase JS auth."""
    if request.session.get('supabase_token'):
        return redirect('quizzes:explore')
    
    context = {
        'supabase_url': settings.SUPABASE_URL,
        'supabase_anon_key': settings.SUPABASE_ANON_KEY,
    }
    return render(request, 'accounts/signup.html', context)


@csrf_exempt
@require_POST
def auth_callback(request):
    """
    Receive JWT after Supabase client-side authentication.
    Stores token in session and creates UserProfile if needed.
    """
    try:
        data = json.loads(request.body)
        access_token = data.get('access_token')
        
        if not access_token:
            return JsonResponse({'error': 'No access token provided'}, status=400)
        
        # Store token in session
        request.session['supabase_token'] = access_token
        
        # Also store refresh token if provided
        refresh_token = data.get('refresh_token')
        if refresh_token:
            request.session['supabase_refresh_token'] = refresh_token
        
        return JsonResponse({'success': True, 'redirect': '/quizzes/explore/'})
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)


def logout_view(request):
    """Clear session and redirect to login."""
    request.session.flush()
    return redirect('accounts:login')


def profile_view(request):
    """User profile page."""
    if not request.user_profile:
        return redirect('accounts:login')
    
    context = {
        'profile': request.user_profile,
    }
    return render(request, 'accounts/profile.html', context)


@require_POST
def update_profile(request):
    """Update user profile via HTMX."""
    if not request.user_profile:
        return JsonResponse({'error': 'Not authenticated'}, status=401)
    
    profile = request.user_profile
    profile.name = request.POST.get('name', profile.name)
    profile.avatar_url = request.POST.get('avatar_url', profile.avatar_url)
    profile.save()
    
    return render(request, 'accounts/partials/profile_card.html', {'profile': profile})
