from rest_framework.views import APIView
from django.http import JsonResponse
from rest_framework import permissions

from instaband.setlist_suggester import generate_set_list, predict_instruments


class SetlistSuggesterApi(APIView):

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        theme = request.data.get("theme", "").strip()[:200]
        if not theme:
            return JsonResponse({"error": "Enter a theme."}, status=400)

        exclude = request.data.get("exclude", [])
        exclude_strings = [f"{s['title']} - {s['artist']}" for s in exclude]
        try:
            set_list = generate_set_list(theme, exclude=exclude_strings)
        except Exception:
            return JsonResponse(
                {"error": "Could not generate songs."},
                status=502
            )

        return JsonResponse(set_list.model_dump())


class InstrumentSuggesterApi(APIView):

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        title = request.POST.get("title", "").strip()[:200]
        artist = request.POST.get("artist", "").strip()[:200]
        if not title or not artist:
            return JsonResponse({"error": "Enter a title and artist."}, status=400)
        try:
            parts = predict_instruments(artist, title)
        except Exception:
            return JsonResponse(
                {"error": "Could not generate songs."},
                status=502
            )

        return JsonResponse(parts.model_dump())
