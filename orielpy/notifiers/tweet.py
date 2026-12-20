import cherrystrap
import orielpy

from cherrystrap import logger, formatter
from orielpy import common

# parse_qsl moved to urlparse module in v2.6
try:
    from urllib.parse import parse_qsl #@UnusedImport
except:
    from cgi import parse_qsl #@Reimport

import oauth2 as oauth
import twitter

class TwitterNotifier:

    # The Twitter application (consumer) key/secret are supplied per install
    # via the configuration (Settings > Notifications), not hardcoded here.
    REQUEST_TOKEN_URL = 'https://api.twitter.com/oauth/request_token'
    ACCESS_TOKEN_URL  = 'https://api.twitter.com/oauth/access_token'
    AUTHORIZATION_URL = 'https://api.twitter.com/oauth/authorize'
    SIGNIN_URL        = 'https://api.twitter.com/oauth/authenticate'


    def notify_health(self, output):
        self._notifyTwitter('OrielPy: '+common.notifyStrings[common.NOTIFY_PREPEND]+output)

    def test_notify(self):
        return self._notifyTwitter("This is a test notification from OrielPy / " + formatter.now(), force=True)

    def _credentials_configured(self):
        if not orielpy.TWITTER_CONSUMER_KEY or not orielpy.TWITTER_CONSUMER_SECRET:
            logger.error('Twitter consumer key/secret are not configured; '
                         'set them under Settings > Notifications.')
            return False
        return True

    def _get_authorization(self):

        if not self._credentials_configured():
            return None

        signature_method_hmac_sha1 = oauth.SignatureMethod_HMAC_SHA1() #@UnusedVariable
        oauth_consumer             = oauth.Consumer(key=orielpy.TWITTER_CONSUMER_KEY, secret=orielpy.TWITTER_CONSUMER_SECRET)
        oauth_client               = oauth.Client(oauth_consumer)

        logger.info('Requesting temp token from Twitter')

        resp, content = oauth_client.request(self.REQUEST_TOKEN_URL, 'GET')

        if resp['status'] != '200':
            logger.info('Invalid respond from Twitter requesting temp token: %s' % resp['status'])
        else:
            request_token = dict(parse_qsl(content.decode('UTF-8')))

            orielpy.TWITTER_TOKEN = request_token.get('oauth_token')
            orielpy.TWITTER_SECRET = request_token.get('oauth_token_secret')

            return self.AUTHORIZATION_URL+"?oauth_token="+ request_token.get('oauth_token')

    def _get_credentials(self, key):
        if not self._credentials_configured():
            return False

        request_token = {}

        request_token['oauth_token'] = orielpy.TWITTER_TOKEN
        request_token['oauth_token_secret'] = orielpy.TWITTER_SECRET
        request_token['oauth_callback_confirmed'] = 'true'

        token = oauth.Token(request_token.get('oauth_token'), request_token.get('oauth_token_secret'))
        token.set_verifier(key)

        logger.info('Generating and signing request for an access token using key '+key)

        signature_method_hmac_sha1 = oauth.SignatureMethod_HMAC_SHA1() #@UnusedVariable
        oauth_consumer             = oauth.Consumer(key=orielpy.TWITTER_CONSUMER_KEY, secret=orielpy.TWITTER_CONSUMER_SECRET)
        logger.info('oauth_consumer: '+str(oauth_consumer))
        oauth_client  = oauth.Client(oauth_consumer, token)
        logger.info('oauth_client: '+str(oauth_client))
        resp, content = oauth_client.request(self.ACCESS_TOKEN_URL, method='POST', body='oauth_verifier=%s' % key)
        logger.info('resp, content: '+str(resp)+','+str(content))

        access_token  = dict(parse_qsl(content.decode('UTF-8')))
        logger.info('access_token: '+str(access_token))

        logger.info('resp[status] = '+str(resp['status']))
        if resp['status'] != '200':
            logger.error('The request for a token with did not succeed: '+str(resp['status']))
            return False
        else:
            logger.info('Your Twitter Access Token key: %s' % access_token.get('oauth_token'))
            logger.info('Access Token secret: %s' % access_token.get('oauth_token_secret'))
            orielpy.TWITTER_TOKEN = access_token.get('oauth_token')
            orielpy.TWITTER_SECRET = access_token.get('oauth_token_secret')
            return True


    def _send_tweet(self, message=None):

        if not self._credentials_configured():
            return False

        username=orielpy.TWITTER_CONSUMER_KEY
        password=orielpy.TWITTER_CONSUMER_SECRET
        access_token_key=orielpy.TWITTER_TOKEN
        access_token_secret=orielpy.TWITTER_SECRET

        logger.info(u"Sending tweet: "+message)

        api = twitter.Api(username, password, access_token_key, access_token_secret)

        try:
            api.PostUpdate(message)
        except Exception as e:
            logger.error(u"Error Sending Tweet: %s" %e)
            return False

        return True

    def _notifyTwitter(self, message='', force=False):
        prefix = orielpy.TWITTER_PREFIX

        if not orielpy.TWITTER_ENABLED and not force:
            return False

        return self._send_tweet(prefix+": "+message)

notifier = TwitterNotifier
