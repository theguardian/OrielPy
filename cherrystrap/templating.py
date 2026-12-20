import os
import cherrypy
from mako.template import Template
from mako.lookup import TemplateLookup
from mako import exceptions

import cherrystrap

def page_api_token():
    """The API token to embed in a page, or '' if the visitor may not have it.

    Pages call the JSON API with the token, so it has to be in the page, but
    only for visitors who could reach the app anyway: everyone when no
    password is set, otherwise only a logged-in session. Unauthenticated
    pages (the login form, error pages) get no token.
    """
    # Imported here: cherrystrap.auth imports this module.
    from cherrystrap.auth import SESSION_KEY
    if not cherrystrap.HTTP_PASS:
        return cherrystrap.API_TOKEN
    try:
        if cherrypy.session.get(SESSION_KEY):
            return cherrystrap.API_TOKEN
    except AttributeError:
        # Sessions are not enabled on this path
        pass
    return ''

def serve_template(templatename, **kwargs):
    kwargs.setdefault('api_token', page_api_token())

    interface_dir = os.path.join(str(cherrystrap.PROG_DIR), 'static/interfaces/')
    template_dir = os.path.join(str(interface_dir), cherrystrap.HTTP_LOOK)

    _hplookup = TemplateLookup(directories=[template_dir])

    try:
        template = _hplookup.get_template(templatename)
        return template.render(**kwargs)
    except:
        return exceptions.html_error_template().render()
