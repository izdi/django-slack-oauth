from django.contrib.auth import get_user_model
from django.contrib.messages.storage.fallback import FallbackStorage
from django.test import RequestFactory, TestCase

from django_slack_oauth.models import SlackOAuthRequest, SlackUser
from django_slack_oauth.pipelines import log_request, slack_user


class PipelineTests(TestCase):
    def test_log_request_preserves_token_for_slack_user(self):
        request = RequestFactory().get('/')
        request.user = get_user_model().objects.create_user(username='alice')
        request.session = {}
        request._messages = FallbackStorage(request)
        payload = {'access_token': 'test-token', 'team_id': 'T123'}

        request, data = log_request(request, payload)
        slack_user(request, data)

        self.assertEqual(payload['access_token'], 'test-token')
        for record in (SlackOAuthRequest.objects.get(), SlackUser.objects.get()):
            self.assertEqual(record.access_token, 'test-token')
            self.assertEqual(record.extras, {'team_id': 'T123'})
