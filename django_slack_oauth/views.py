# -*- coding: utf-8 -*-

import uuid

try:
    from urllib.parse import urlencode
except ImportError:
    from urllib import urlencode

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.urlresolvers import reverse
from django.http.response import HttpResponseRedirect
from django.utils.decorators import method_decorator
from django.views.generic import RedirectView

import requests

from . import settings
from hub.models import EmploymentRWC, Company, Employee
from hub.spoke_models import OAuthTokenServer, SpokeOwner, Spoke, DefaultSpokes

from faker import Faker
faker = Faker()


from django_mongoengine.mongo_auth.models import make_password


__all__ = (
    'SlackAuthView',
)


class StateMismatch(Exception):
    pass

# TODO: Need to replace this with reading from request.
def company():
    return Company.get_or_create(
        primaryEmail='myprasanna@gmail.com',
        defaults={
            'name': 'Test Company',
        }
    )


def employee():
    return Employee.get_or_create(email='usman.ghani@gmail.com', defaults={
        'firstName': 'Usman',
        'lastName': 'Ghani',
        'username': 'usman.ghani@gmail.com',
        'password': make_password(faker.password())
    })


def erole():
    return EmploymentRWC.get_or_create(company=company(), defaults={
        'user_cache': employee()
    })


def owner():
    er = erole()
    return SpokeOwner.get_or_create(company=er.company,
        spoke=Spoke.get(DefaultSpokes.SLACK), role=er)


class SlackAuthView(RedirectView):
    permanent = True

    text_error = 'Attempt to update has failed. Please try again.'

    @method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
        return super(SlackAuthView, self).dispatch(request, *args, **kwargs)

    @property
    def cache_key(self):
        return 'slack:' + str(self.request.user)

    def get(self, request, *args, **kwargs):
        code = request.GET.get('code')
        if not code:
            return self.auth_request()

        self.validate_state(request.GET.get('state'))

        access_content = self.oauth_access(code)
        if not access_content.status_code == 200:
            return self.error_message()

        api_data = access_content.json()
        if not api_data['ok']:
            return self.error_message(api_data['error'])

        OAuthTokenServer.storeOAuthCode(owner(), api_data.pop('access_token'), api_data)
        messages.add_message(request, messages.SUCCESS, 'Your account has been successfully updated with '
                                                        'Slack. You can share your messages within your slack '
                                                        'domain.')

        return self.response()

    def auth_request(self):
        state = self.store_state()

        params = urlencode({
            'client_id': settings.SLACK_CLIENT_ID,
            'redirect_uri': self.request.build_absolute_uri(reverse('slack_provisioning:slack_auth')),
            'scope': settings.SLACK_SCOPE,
            'state': state,
        })

        return self.response(settings.SLACK_AUTHORIZATION_URL + '?' + params)

    def oauth_access(self, code):
        params = {
            'client_id': settings.SLACK_CLIENT_ID,
            'client_secret': settings.SLACK_CLIENT_SECRET,
            'code': code,
            'redirect_uri': self.request.build_absolute_uri(reverse('slack_provisioning:slack_auth')),
        }

        return requests.get(settings.SLACK_OAUTH_ACCESS_URL, params=params)

    def validate_state(self, state):
        #state_before = cache.get(self.cache_key)
        #cache.delete(self.cache_key)
        #if state_before != state:
         #   raise StateMismatch('State mismatch upon authorization completion.'
          #                      ' Try new request.')
        return True

    def store_state(self):
        #state = str(uuid.uuid4())[:6]
        #cache.set(self.cache_key, state)
        #return state
        return;

    def error_message(self, msg=text_error):
        messages.add_message(self.request, messages.ERROR, '%s' % msg)
        return self.response()

    def response(self, redirect=settings.SLACK_SUCCESS_REDIRECT_URL):
        return HttpResponseRedirect(redirect)
