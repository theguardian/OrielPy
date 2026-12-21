import time, datetime, base64
from time import strptime

def schedulerTest():
    now = datetime.datetime.now()
    print("Scheduled Job completed at "+now.strftime("%Y-%m-%d %H:%M:%S"))
    return now.strftime("%Y-%m-%d %H:%M:%S")

def now():
    now = datetime.datetime.now()
    return now.strftime("%Y-%m-%d %H:%M:%S")

def today():
    today = datetime.date.today()
    yyyymmdd = datetime.date.isoformat(today)
    return yyyymmdd

def age(histdate):
    nowdate = datetime.date.today()
    m1, d1, y1 = (int(x) for x in nowdate.split('-'))
    m2, d2, y2 = (int(x) for x in histdate.split('-'))
    date1 = datetime.date(y1, m1, d1)
    date2 = datetime.date(y2, m2, d2)
    age = date1 - date2
    return age.days

def datecompare(nzbdate, control_date):
    y1 = int(nzbdate.split('-')[0])
    m1 = int(nzbdate.split('-')[1])
    d1 = int(nzbdate.split('-')[2])
    y2 = int(control_date.split('-')[0])
    m2 = int(control_date.split('-')[1])
    d2 = int(control_date.split('-')[2])
    date1 = datetime.date(y1, m1, d1)
    date2 = datetime.date(y2, m2, d2)
    age = date1 - date2
    return age.days


def checked(variable):
    if variable:
        return 'Checked'
    else:
        return ''

# NOTE: this is weak XOR-style obfuscation with a hardcoded key, not real
# encryption; it only lightly obscures the stored MySQL password. It is kept
# here for backward compatibility with existing config files. See the audit
# note (M1) about replacing it with a real secret store.
def encode(key, clear):
    enc = []
    for i in range(len(clear)):
        key_c = key[i % len(key)]
        enc_c = chr((ord(clear[i]) + ord(key_c)) % 256)
        enc.append(enc_c)
    enc_bytes = "".join(enc).encode("latin-1")
    return base64.urlsafe_b64encode(enc_bytes).decode("ascii")

def decode(key, enc):
    dec = []
    enc = base64.urlsafe_b64decode(enc.encode("utf-8"))
    for i in range(len(enc)):
        key_c = key[i % len(key)]
        # In Python 3 indexing bytes yields an int, so no ord() is needed.
        dec_c = chr((256 + enc[i] - ord(key_c)) % 256)
        dec.append(dec_c)
    return "".join(dec)

def latinToAscii(unicrap):
    """
    From couch potato
    """
    xlate = {0xc0:'A', 0xc1:'A', 0xc2:'A', 0xc3:'A', 0xc4:'A', 0xc5:'A',
        0xc6:'Ae', 0xc7:'C',
        0xc8:'E', 0xc9:'E', 0xca:'E', 0xcb:'E', 0x86:'e',
        0xcc:'I', 0xcd:'I', 0xce:'I', 0xcf:'I',
        0xd0:'Th', 0xd1:'N',
        0xd2:'O', 0xd3:'O', 0xd4:'O', 0xd5:'O', 0xd6:'O', 0xd8:'O',
        0xd9:'U', 0xda:'U', 0xdb:'U', 0xdc:'U',
        0xdd:'Y', 0xde:'th', 0xdf:'ss',
        0xe0:'a', 0xe1:'a', 0xe2:'a', 0xe3:'a', 0xe4:'a', 0xe5:'a',
        0xe6:'ae', 0xe7:'c',
        0xe8:'e', 0xe9:'e', 0xea:'e', 0xeb:'e', 0x0259:'e',
        0xec:'i', 0xed:'i', 0xee:'i', 0xef:'i',
        0xf0:'th', 0xf1:'n',
        0xf2:'o', 0xf3:'o', 0xf4:'o', 0xf5:'o', 0xf6:'o', 0xf8:'o',
        0xf9:'u', 0xfa:'u', 0xfb:'u', 0xfc:'u',
        0xfd:'y', 0xfe:'th', 0xff:'y',
        0xa1:'!', 0xa2:'{cent}', 0xa3:'{pound}', 0xa4:'{currency}',
        0xa5:'{yen}', 0xa6:'|', 0xa7:'{section}', 0xa8:'{umlaut}',
        0xa9:'{C}', 0xaa:'{^a}', 0xab:'<<', 0xac:'{not}',
        0xad:'-', 0xae:'{R}', 0xaf:'_', 0xb0:'{degrees}',
        0xb1:'{+/-}', 0xb2:'{^2}', 0xb3:'{^3}', 0xb4:"'",
        0xb5:'{micro}', 0xb6:'{paragraph}', 0xb7:'*', 0xb8:'{cedilla}',
        0xb9:'{^1}', 0xba:'{^o}', 0xbb:'>>',
        0xbc:'{1/4}', 0xbd:'{1/2}', 0xbe:'{3/4}', 0xbf:'?',
        0xd7:'*', 0xf7:'/'
        }

    r = ''
    for i in unicrap:
        if ord(i) in xlate:
            r += xlate[ord(i)]
        elif ord(i) >= 0x80:
            pass
        else:
            r += str(i)
    return r

def replace_all(text, dic):
    for i, j in dic.items():
        text = text.replace(i, j)
    return text

def create_https_certificates(ssl_cert, ssl_key):
    """
    Create a self-signed certificate and its private key, and store them in
    'ssl_cert' and 'ssl_key'. Uses the openssl command. Returns whether it
    worked.
    """
    import os, socket, subprocess
    from cherrystrap import logger

    names = "DNS:localhost,DNS:%s,IP:127.0.0.1" % socket.gethostname()
    try:
        for path in (ssl_cert, ssl_key):
            os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        # openssl makes the key file readable by its owner only
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048",
            "-nodes", "-sha256", "-days", "3650", "-subj", "/CN=CherryStrap",
            "-addext", "subjectAltName=" + names,
            "-keyout", ssl_key, "-out", ssl_cert],
            check=True, capture_output=True, text=True)
    except (OSError, subprocess.CalledProcessError) as e:
        logger.error("Error creating SSL key and certificate: %s %s"
            % (e, getattr(e, 'stderr', None) or ''))
        # Neither file existed before, so don't leave half a pair behind
        for path in (ssl_cert, ssl_key):
            if os.path.exists(path):
                os.remove(path)
        return False

    logger.info("Created a self-signed certificate: %s" % ssl_cert)
    return True
