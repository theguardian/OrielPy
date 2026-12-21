import os, sys, cherrypy
import cherrystrap
import portend
from cherrystrap import logger
from cherrystrap.webServe import WebInterface
from cherrystrap import apiServe
from cherrystrap.formatter import create_https_certificates

def write_health_url(protocol, host, port, root):
    """Record where the app is listening, for healthcheck.py to probe. Only
    done when ORIELPY_HEALTH_FILE is set, as it is in the Docker image."""
    health_file = os.environ.get('ORIELPY_HEALTH_FILE')
    if not health_file:
        return

    # A wildcard address can be listened on but not connected to
    if host in ('', '0.0.0.0'):
        host = '127.0.0.1'
    elif host == '::':
        host = '::1'
    if ':' in host:
        host = '[%s]' % host

    try:
        with open(health_file, 'w') as fp:
            fp.write('%s://%s:%d%s/healthz' % (protocol, host, port, root.rstrip('/')))
    except IOError as e:
        logger.error("Unable to write health check file '%s': %s" % (health_file, e))

def initialize(options={}):

    https_enabled = options['sslEnabled']
    https_cert = options['sslCert']
    https_key = options['sslKey']

    if https_enabled:
        # If neither the HTTPS certificate nor key exists, try to make
        # self-signed ones. If only one is missing, leave the other alone: it
        # may be the user's own.
        if https_cert and https_key and not os.path.exists(https_cert) and not os.path.exists(https_key):
            if not create_https_certificates(https_cert, https_key):
                logger.warn("Unable to create certificate and key. Disabling " \
                    "HTTPS")
                https_enabled = False

        if not (os.path.exists(https_cert) and os.path.exists(https_key)):
            logger.warn("Disabled HTTPS because of missing certificate and " \
                "key.")
            https_enabled = False

    options_dict = {
        'log.screen':           False,
        'server.thread_pool':   10,
        'server.socket_port':   int(options['httpPort']),
        'server.socket_host':   str(options['httpHost']),
        'engine.autoreload.on': False,
        }

    if https_enabled:
        options_dict['server.ssl_certificate'] = https_cert
        options_dict['server.ssl_private_key'] = https_key
        protocol = "https"
    else:
        protocol = "http"

    logger.info("Starting %s on %s://%s:%d/" % (cherrystrap.APP_NAME, protocol,
        options['httpHost'], options['httpPort']))

    cherrypy.config.update(options_dict)

    webConf = {
        '/': {
            'tools.staticdir.root': os.path.join(cherrystrap.PROG_DIR, 'static')
        },
        '/interfaces':{
            'tools.staticdir.on': True,
            'tools.staticdir.dir': "interfaces"
        },
        '/images':{
            'tools.staticdir.on': True,
            'tools.staticdir.dir': "images"
        },
        '/css':{
            'tools.staticdir.on': True,
            'tools.staticdir.dir': "css"
        },
        '/js':{
            'tools.staticdir.on': True,
            'tools.staticdir.dir': "js"
        },
        '/fonts':{
            'tools.staticdir.on': True,
            'tools.staticdir.dir': "fonts"
        },
        '/favicon.ico':{
            'tools.staticfile.on': True,
            'tools.staticfile.filename': os.path.join(cherrystrap.PROG_DIR, 'static/images/favicon.ico')
        }
    }

    # Prevent time-outs
    # deprecated
    # cherrypy.engine.timeout_monitor.unsubscribe()
    cherrypy.tree.mount(WebInterface(), options['httpRoot'], config = webConf)

    # Load API endpoints
    cherrypy.tree.mount(apiServe.settings(), cherrystrap.HTTP_ROOT+'/api/v1/settings',
        {'/': {'request.dispatch': cherrypy.dispatch.MethodDispatcher()}})
    cherrypy.tree.mount(apiServe.applicationlog(), cherrystrap.HTTP_ROOT+'/api/v1/applicationlog',
        {'/': {'request.dispatch': cherrypy.dispatch.MethodDispatcher()}})
    cherrypy.tree.mount(apiServe.static(), cherrystrap.HTTP_ROOT+'/api/v1/static',
        {'/': {'request.dispatch': cherrypy.dispatch.MethodDispatcher()}})
    cherrypy.tree.mount(apiServe.diskio(), cherrystrap.HTTP_ROOT+'/api/v1/diskio',
        {'/': {'request.dispatch': cherrypy.dispatch.MethodDispatcher()}})
    cherrypy.tree.mount(apiServe.sysfiles(), cherrystrap.HTTP_ROOT+'/api/v1/sysfiles',
        {'/': {'request.dispatch': cherrypy.dispatch.MethodDispatcher()}})
    cherrypy.tree.mount(apiServe.cpuload(), cherrystrap.HTTP_ROOT+'/api/v1/cpuload',
        {'/': {'request.dispatch': cherrypy.dispatch.MethodDispatcher()}})
    cherrypy.tree.mount(apiServe.memload(), cherrystrap.HTTP_ROOT+'/api/v1/memload',
        {'/': {'request.dispatch': cherrypy.dispatch.MethodDispatcher()}})
    cherrypy.tree.mount(apiServe.swapload(), cherrystrap.HTTP_ROOT+'/api/v1/swapload',
        {'/': {'request.dispatch': cherrypy.dispatch.MethodDispatcher()}})
    cherrypy.tree.mount(apiServe.partitions(), cherrystrap.HTTP_ROOT+'/api/v1/partitions',
        {'/': {'request.dispatch': cherrypy.dispatch.MethodDispatcher()}})
    cherrypy.tree.mount(apiServe.networkload(), cherrystrap.HTTP_ROOT+'/api/v1/networkload',
        {'/': {'request.dispatch': cherrypy.dispatch.MethodDispatcher()}})
    cherrypy.tree.mount(apiServe.logs(), cherrystrap.HTTP_ROOT+'/api/v1/logs',
        {'/': {'request.dispatch': cherrypy.dispatch.MethodDispatcher()}})
    cherrypy.tree.mount(apiServe.systemlogs(), cherrystrap.HTTP_ROOT+'/api/v1/systemlogs',
        {'/': {'request.dispatch': cherrypy.dispatch.MethodDispatcher()}})
    cherrypy.tree.mount(apiServe.processes(), cherrystrap.HTTP_ROOT+'/api/v1/processes',
        {'/': {'request.dispatch': cherrypy.dispatch.MethodDispatcher()}})
    cherrypy.tree.mount(apiServe.sysprocesses(), cherrystrap.HTTP_ROOT+'/api/v1/sysprocesses',
        {'/': {'request.dispatch': cherrypy.dispatch.MethodDispatcher()}})
    cherrypy.tree.mount(apiServe.rules(), cherrystrap.HTTP_ROOT+'/api/v1/rules',
        {'/': {'request.dispatch': cherrypy.dispatch.MethodDispatcher()}})
    cherrypy.tree.mount(apiServe.health(), cherrystrap.HTTP_ROOT+'/api/v1/health',
        {'/': {'request.dispatch': cherrypy.dispatch.MethodDispatcher()}})
    cherrypy.engine.autoreload.subscribe()

    try:
        portend.Checker().assert_free(options['httpHost'], options['httpPort'])
        cherrypy.server.start()
        #cherrypy.engine.start() is good for dev mode, but breaks --daemon
    except IOError:
        print ('Failed to start on port: %i. Is something else running?' % (options['httpPort']))
        sys.exit(0)

    cherrypy.server.wait()

    write_health_url(protocol, str(options['httpHost']), int(options['httpPort']),
        options['httpRoot'])
