"""
Supabase JWT Authentication Middleware.
Verifies JWT tokens from Supabase Auth and attaches
the UserProfile to the request object.
"""
import jwt
import base64
import logging
from django.conf import settings
from django.http import JsonResponse
from accounts.models import UserProfile

logger = logging.getLogger(__name__)

# Paths that don't require authentication
PUBLIC_PATHS = [
    '/accounts/login/',
    '/accounts/signup/',
    '/accounts/callback/',
    '/admin/',
    '/static/',
    '/favicon.ico',
]


def _get_jwt_secret():
    """Get the JWT secret, handling base64-encoded secrets from Supabase."""
    secret = settings.SUPABASE_JWT_SECRET
    if not secret:
        return b''
    # Supabase JWT secrets are typically base64-encoded
    try:
        decoded = base64.b64decode(secret)
        return decoded
    except Exception:
        return secret.encode('utf-8') if isinstance(secret, str) else secret


class SupabaseJWTMiddleware:
    """Middleware to verify Supabase JWT tokens."""

    def __init__(self, get_response):
        self.get_response = get_response
        self._jwt_secret = _get_jwt_secret()

    def __call__(self, request):
        # Skip auth for public paths
        if self._is_public_path(request.path):
            request.user_profile = None
            return self.get_response(request)

        # Try to get JWT token
        token = self._extract_token(request)

        if not token:
            from django.shortcuts import redirect
            return redirect('accounts:login')

        # Verify JWT
        payload = self._verify_token(token)

        if not payload:
            request.session.pop('supabase_token', None)
            from django.shortcuts import redirect
            return redirect('accounts:login')

        # Get or create user profile
        supabase_uid = payload.get('sub')
        email = payload.get('email', '')

        if not supabase_uid:
            from django.shortcuts import redirect
            return redirect('accounts:login')

        user_profile, created = UserProfile.objects.get_or_create(
            supabase_uid=supabase_uid,
            defaults={
                'email': email,
                'name': payload.get('user_metadata', {}).get('full_name', '') or email.split('@')[0],
            }
        )

        if not created and user_profile.email != email and email:
            user_profile.email = email
            user_profile.save(update_fields=['email'])

        request.user_profile = user_profile
        return self.get_response(request)

    def _verify_token(self, token):
        """Try multiple approaches to verify the JWT token."""
        # Approach 1: base64-decoded secret with audience
        for secret in [self._jwt_secret, settings.SUPABASE_JWT_SECRET]:
            for audience in ['authenticated', None]:
                try:
                    kwargs = {
                        'algorithms': ['HS256'],
                    }
                    if audience:
                        kwargs['audience'] = audience
                    return jwt.decode(token, secret, **kwargs)
                except jwt.ExpiredSignatureError:
                    logger.warning('JWT token expired')
                    return None
                except jwt.InvalidTokenError:
                    continue

        # Fallback: decode without verification in DEBUG mode
        if settings.DEBUG:
            try:
                payload = jwt.decode(token, options={"verify_signature": False})
                logger.warning('JWT signature verification skipped in DEBUG mode. Fix SUPABASE_JWT_SECRET in .env!')
                return payload
            except Exception:
                pass

        logger.error('All JWT verification attempts failed')
        return None

    def _extract_token(self, request):
        """Extract JWT from session or Authorization header."""
        token = request.session.get('supabase_token')
        if token:
            return token

        auth_header = request.META.get('HTTP_AUTHORIZATION', '')
        if auth_header.startswith('Bearer '):
            return auth_header[7:]

        return None

    def _is_public_path(self, path):
        """Check if the request path is public."""
        return any(path.startswith(p) for p in PUBLIC_PATHS)
