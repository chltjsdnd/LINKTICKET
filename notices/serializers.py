from rest_framework import serializers

from .models import Notice


class NoticeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notice
        fields = ["notice_id", "notice_type", "title", "content", "is_published", "published_at", "view_count", "created_at", "image"]
        read_only_fields = ["notice_id", "view_count", "created_at"]
