# Desactiver pour economiser api
GOOGLE_MAPS_API_KEY = 'AIzaSyD15uFot6oCJ3Kpb-IiZukIKnQibPoFBBE' 

# Ajouter dans TEMPLATES context_processors
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'livrago.context_processors.google_maps_api_key',
            ],
        },
    },
] 

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'livrago.middleware.SessionRoleMiddleware',  
] 

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'livrago',
    'adminpage',
    'django_neomodel',
]

NEO4J_BOLT_URL = 'bolt://neo4j:P@ssw0rd@localhost:7687' 