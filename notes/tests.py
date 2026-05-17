from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Note, NoteAttachment


User = get_user_model()


class NoteAttachmentAPITests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(email='owner@example.com', password='Password123!')
        self.shared_user = User.objects.create_user(email='shared@example.com', password='Password123!')
        self.other_user = User.objects.create_user(email='other@example.com', password='Password123!')
        self.note = Note.objects.create(
            owner=self.owner,
            title='Roadmap',
            content='Attachment metadata test',
        )
        self.note.shared_with.add(self.shared_user, through_defaults={'shared_by': self.owner})
        self.url = f'/notes/{self.note.id}/attachments'

    def test_owner_can_create_and_list_attachment_metadata(self):
        self.client.force_authenticate(self.owner)

        response = self.client.post(self.url, {
            'filename': 'brief.pdf',
            'size': 2048,
            'url': 'https://example.com/files/brief.pdf',
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['filename'], 'brief.pdf')
        self.assertEqual(response.data['size'], 2048)
        self.assertEqual(response.data['url'], 'https://example.com/files/brief.pdf')
        self.assertEqual(NoteAttachment.objects.filter(note=self.note).count(), 1)

        list_response = self.client.get(self.url)
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_response.data), 1)
        self.assertEqual(list_response.data[0]['filename'], 'brief.pdf')

    def test_shared_user_can_list_but_not_create_attachment_metadata(self):
        NoteAttachment.objects.create(
            note=self.note,
            filename='shared.png',
            size=512,
            url='https://example.com/shared.png',
        )
        self.client.force_authenticate(self.shared_user)

        list_response = self.client.get(self.url)
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_response.data), 1)

        create_response = self.client.post(self.url, {
            'filename': 'not-allowed.txt',
            'size': 1,
            'url': 'https://example.com/not-allowed.txt',
        }, format='json')
        self.assertEqual(create_response.status_code, status.HTTP_403_FORBIDDEN)

    def test_unshared_user_cannot_list_attachment_metadata(self):
        self.client.force_authenticate(self.other_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class CollaborativeEditingAPITests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(email='owner-edit@example.com', password='Password123!')
        self.shared_user = User.objects.create_user(email='shared-edit@example.com', password='Password123!')
        self.other_user = User.objects.create_user(email='other-edit@example.com', password='Password123!')
        self.note = Note.objects.create(
            owner=self.owner,
            title='Original title',
            content='Original content',
        )
        self.note.shared_with.add(self.shared_user, through_defaults={'shared_by': self.owner})
        self.url = f'/notes/{self.note.id}'

    def test_shared_user_can_update_shared_note(self):
        self.client.force_authenticate(self.shared_user)

        response = self.client.put(self.url, {
            'title': 'Collaborative title',
            'content': 'Updated by shared user',
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.note.refresh_from_db()
        self.assertEqual(self.note.title, 'Collaborative title')
        self.assertEqual(self.note.content, 'Updated by shared user')

    def test_unshared_user_cannot_update_note(self):
        self.client.force_authenticate(self.other_user)

        response = self.client.put(self.url, {
            'title': 'Blocked edit',
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class NotesListResponseShapeTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(email='list-owner@example.com', password='Password123!')
        Note.objects.create(owner=self.owner, title='List note', content='Plain response shape')

    def test_notes_list_returns_plain_array_by_default(self):
        self.client.force_authenticate(self.owner)

        response = self.client.get('/notes')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)
        self.assertEqual(response.data[0]['title'], 'List note')

    def test_notes_list_returns_paginated_object_when_requested(self):
        self.client.force_authenticate(self.owner)

        response = self.client.get('/notes?page=1')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, dict)
        self.assertIn('results', response.data)
