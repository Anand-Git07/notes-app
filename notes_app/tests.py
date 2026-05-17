from rest_framework import status
from rest_framework.test import APITestCase


class AboutAPITests(APITestCase):
    def test_about_returns_feature_key(self):
        response = self.client.get('/about')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('my_features', response.data)
