from rest_framework import serializers

from .models import ActivityLog


class ActivityLogUserSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    username = serializers.CharField(read_only=True)
    email = serializers.EmailField(read_only=True)
    full_name = serializers.CharField(read_only=True)


class ActivityLogSerializer(serializers.ModelSerializer):
    user = ActivityLogUserSerializer(read_only=True)
    company_id = serializers.UUIDField(source="company.id", read_only=True, allow_null=True)

    class Meta:
        model = ActivityLog
        fields = [
            "id",
            "company_id",
            "user",
            "action",
            "module",
            "description",
            "entity_type",
            "entity_id",
            "ip_address",
            "created_at",
        ]
        read_only_fields = fields
