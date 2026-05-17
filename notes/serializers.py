from rest_framework import serializers
from .models import Note, NoteAttachment


class NoteSerializer(serializers.ModelSerializer):
    owner_email = serializers.EmailField(source='owner.email', read_only=True)
    is_shared = serializers.SerializerMethodField()

    class Meta:
        model = Note
        fields = [
            'id', 'title', 'content', 'is_pinned', 'is_shared',
            'owner_email', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'owner_email', 'created_at', 'updated_at', 'is_shared']

    def get_is_shared(self, obj):
        return obj.shared_with.exists()


class NoteCreateSerializer(serializers.ModelSerializer):
    title = serializers.CharField(required=True, allow_blank=False)
    content = serializers.CharField(required=True, allow_blank=False)

    class Meta:
        model = Note
        fields = ['title', 'content', 'is_pinned']

    def validate_title(self, value):
        if not value.strip():
            raise serializers.ValidationError("Title cannot be empty.")
        return value.strip()

    def validate_content(self, value):
        if not value.strip():
            raise serializers.ValidationError("Content cannot be empty.")
        return value.strip()

    def create(self, validated_data):
        validated_data['owner'] = self.context['request'].user
        return super().create(validated_data)


class NoteUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Note
        fields = ['title', 'content', 'is_pinned']

    def validate_title(self, value):
        if value is not None and not value.strip():
            raise serializers.ValidationError("Title cannot be empty.")
        return value.strip() if value else value

    def update(self, instance, validated_data):
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance


class ShareNoteSerializer(serializers.Serializer):
    share_with_email = serializers.EmailField()

    def validate_share_with_email(self, value):
        return value.lower().strip()


class NoteAttachmentSerializer(serializers.ModelSerializer):
    note_id = serializers.UUIDField(source='note.id', read_only=True)
    filename = serializers.CharField(required=True, allow_blank=False, max_length=255)
    size = serializers.IntegerField(required=True, min_value=0)
    url = serializers.URLField(required=True, max_length=2000)

    class Meta:
        model = NoteAttachment
        fields = ['id', 'note_id', 'filename', 'size', 'url', 'created_at']
        read_only_fields = ['id', 'note_id', 'created_at']

    def validate_filename(self, value):
        if not value.strip():
            raise serializers.ValidationError("Filename cannot be empty.")
        return value.strip()

    def create(self, validated_data):
        validated_data['note'] = self.context['note']
        return super().create(validated_data)
