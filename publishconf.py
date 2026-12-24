# This file is only used if you use `make publish` or
# explicitly specify it as your config file.

import os
import sys
sys.path.append(os.curdir)
from pelicanconf import *

# Canonical, og:url and JSON-LD links need full URLs
RELATIVE_URLS = False
ROBOTS = "index, follow"

FEED_ALL_ATOM = 'feeds/all.atom.xml'
CATEGORY_FEED_ATOM = 'feeds/{slug}.atom.xml'

DELETE_OUTPUT_DIRECTORY = True

SITEURL = 'https://garybake.com'
SITELOGO = SITEURL + SITELOGO

GOOGLE_ANALYTICS = "G-XCS9RSVN8Z"

DISQUS_SITENAME = "garybake"

# Following items are often useful when publishing

#DISQUS_SITENAME = ""
#GOOGLE_ANALYTICS = ""
