# views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, DetailView
from .models import Produit, Commande, LigneCommande, Livraison, User
from .recommendations import get_similar_products, get_collaborative_filtering_recos
from .routing import find_nearest_livreur
from django.http import JsonResponse
from django.views.decorators.http import require_POST, require_GET
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.forms import UserCreationForm
from django.contrib import messages
from django.contrib.auth import login as auth_login, authenticate, logout as auth_logout, update_session_auth_hash
from .forms import ClientRegisterForm, ClientLoginForm, LivreurRegisterForm
from django.db.models import Q
import time
import random
from django.core.paginator import Paginator
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from functools import wraps
from decimal import Decimal

# Decorateur pour verifier si l'utilisateur est un client
def client_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.error(request, "Vous devez être connecté pour accéder à cette page.")
            return redirect('livrago:login')
        if request.user.role != 'client':
            messages.error(request, "Accès non autorisé. Cette page est réservée aux clients.")
            return redirect('livrago:livreur_home')
        return view_func(request, *args, **kwargs)
    return _wrapped_view

# Decorateur pour verifier si l'utilisateur est un livreur
def livreur_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.error(request, "Vous devez être connecté pour accéder à cette page.")
            return redirect('livrago:livreur_login')
        if request.user.role != 'livreur':
            messages.error(request, "Accès non autorisé. Cette page est réservée aux livreurs.")
            return redirect('livrago:home')
        return view_func(request, *args, **kwargs)
    return _wrapped_view

# Page d'acceuil du site
def home(request):
    is_client_authenticated = request.user.is_authenticated and request.user.role == 'client'
    return render(request, 'livrago/home.html', {'is_client_authenticated': is_client_authenticated})

# Recherche de produit en temps reel
def recherche_produits(request):
    query = request.GET.get('q', '').strip()
    if len(query) >= 2:
        produits = Produit.objects.filter(
            Q(nom__icontains=query) |
            Q(description__icontains=query)
        ).distinct()
        
        produits_data = [{
            'id': produit.id,
            'nom': produit.nom,
            'prix': float(produit.prix),
            'categorie': produit.categorie,
            'image': produit.image.url if produit.image else None
        } for produit in produits]
        
        return JsonResponse({'produits': produits_data})
    return JsonResponse({'produits': []})

# Affichage de la liste des produits avec filtrage par categorie
class ProduitListView(ListView):
    model = Produit
    template_name = 'livrago/produit_list.html'
    context_object_name = 'produits'

    def get_queryset(self):
        queryset = Produit.objects.all()
        categorie = self.request.GET.get('categorie')
        
        if categorie:
            queryset = queryset.filter(categorie=categorie)
        
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Produit.objects.values_list('categorie', flat=True).distinct()
        context['categorie_actuelle'] = self.request.GET.get('categorie')
        return context

# Affichage des détails d'un produit
class ProduitDetailView(DetailView):
    model = Produit
    template_name = 'livrago/produit_detail.html'
    context_object_name = 'produit'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Récupérer les produits similaires (même catégorie)
        # Récupérer les produits similaires via Neo4j
        try:
            # Note: Le service de reco retourne maintenant des 'ProductNode'
            # L'ordre est deja defini (BOUGHT_WITH avant Category)
            similar_nodes = get_similar_products(self.object.nom)
            similar_names = [p.name for p in similar_nodes]
            
            # On preserve l'ordre des suggestions grace a Case/When si besoin, 
            
            produits_db = Produit.objects.filter(nom__in=similar_names)
            # Dictionnaire pour mapper nom -> objet DB
            produits_map = {p.nom: p for p in produits_db}
            
            # Reconstruire la liste dans l'ordre de Neo4j
            ordered_products = []
            for node in similar_nodes:
                if node.name in produits_map:
                    ordered_products.append(produits_map[node.name])
                    
            context['produits_similaires'] = ordered_products
            
        except Exception as e:
            print(f"Erreur Neo4j: {e}")
            # Fallback MysQL
            context['produits_similaires'] = Produit.objects.filter(
                categorie=self.object.categorie
            ).exclude(id=self.object.id)[:4]
        return context

# --- Fonction pour le panier ---
# Recupere le panier de la session
def get_cart(request):
    return request.session.get('cart', {})

# Sauvegarde le panier dans la session
def save_cart(request, cart):
    request.session['cart'] = cart
    request.session.modified = True

# Ajoute un produit au panier
@require_POST
@csrf_exempt
def ajouter_au_panier(request):
    import json
    data = json.loads(request.body)
    produit_id = str(data.get('produit_id'))
    quantite = int(data.get('quantite', 1))
    cart = get_cart(request)
    nouvelle_quantite = cart.get(produit_id, 0) + quantite
    
    if nouvelle_quantite <= 0:
        cart.pop(produit_id, None)
    else:
        cart[produit_id] = nouvelle_quantite
    
    save_cart(request, cart)
    return JsonResponse({'success': True, 'cart': cart})

# Retourne le contenu du panier en JSON
def panier_json(request):
    cart = get_cart(request)
    produits = Produit.objects.filter(id__in=cart.keys())
    items = []
    total = 0
    for produit in produits:
        qte = cart.get(str(produit.id), 0)
        sous_total = float(produit.prix) * qte
        total += sous_total
        items.append({
            'id': produit.id,
            'nom': produit.nom,
            'prix': float(produit.prix),
            'image': produit.image.url if produit.image else '',
            'quantite': qte,
            'sous_total': float(sous_total),
        })
    return JsonResponse({'items': items, 'total': total})

# Inscription d'un nouveau client
def register(request):
    if request.method == 'POST':
        form = ClientRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, "Inscription réussie ! Vous pouvez maintenant vous connecter.")
            return redirect('livrago:login')
    else:
        form = ClientRegisterForm()
    return render(request, 'livrago/register.html', {'form': form})

# Connexion d'un client
def login_view(request):
    if request.method == 'POST':
        form = ClientLoginForm(request.POST)
        if form.is_valid():
            user = form.cleaned_data['user']
            auth_login(request, user)
            messages.success(request, "Connexion réussie !")
            
            # Vérifier s'il y a une intention de checkout
            if request.session.get('checkout_intent'):
                del request.session['checkout_intent']
                request.session.modified = True
                return redirect('livrago:checkout')
            
            return redirect('livrago:home')
    else:
        form = ClientLoginForm()
    return render(request, 'livrago/login.html', {'form': form})

# Deconnexion de l'utilisateur
def logout_view(request):
    user_role = request.user.role if request.user.is_authenticated else None
    
    # Nettoyer la session
    request.session.flush()
    
    # Déconnecter l'utilisateur
    auth_logout(request)
    
    # Forcer la mise à jour de la session
    request.session.modified = True
    
    messages.success(request, "Vous avez été déconnecté avec succès.")
    
    if user_role == 'livreur':
        return redirect('livrago:livreur_home')
    return redirect('livrago:home')

# Profil du client
@client_required
def profile(request):
    return render(request, 'livrago/profile.html')

# Page de paiement
@client_required
def checkout(request):
    cart = get_cart(request)
    produits = Produit.objects.filter(id__in=cart.keys())
    items = []
    total = 0
    for produit in produits:
        qte = cart.get(str(produit.id), 0)
        sous_total = float(produit.prix) * qte
        total += sous_total
        items.append({
            'id': produit.id,
            'nom': produit.nom,
            'prix': float(produit.prix),
            'image': produit.image.url if produit.image else '',
            'quantite': qte,
            'sous_total': float(sous_total),
        })
    
    # Configuration des frais
    SEUIL_LIVRAISON_GRATUITE = 60  # Seuil pour la livraison gratuite
    FRAIS_LIVRAISON_BASE = 7  # Frais de livraison de base
    FRAIS_SERVICE_POURCENTAGE = 0.10  # 10% du total comme frais de service
    
    # Calcul des frais de livraison
    frais_livraison = 0 if total >= SEUIL_LIVRAISON_GRATUITE else FRAIS_LIVRAISON_BASE
    
    # Calcul des frais de service (pourcentage du total)
    frais_service = round(total * FRAIS_SERVICE_POURCENTAGE, 2)
    
    # Calcul du total général
    total_general = total + frais_livraison + frais_service
    
    return render(request, 'livrago/checkout.html', {
        'items': items,
        'total': total,
        'frais_livraison': frais_livraison,
        'frais_service': frais_service,
        'total_general': total_general,
        'seuil_livraison_gratuite': SEUIL_LIVRAISON_GRATUITE,
    })

# Confirmation de la commande
@client_required
def order_confirmation(request):
    if request.method == 'POST':
        cart = get_cart(request)
        produits = Produit.objects.filter(id__in=cart.keys())
        items = []
        total = 0
        for produit in produits:
            qte = cart.get(str(produit.id), 0)
            sous_total = float(produit.prix) * qte
            total += sous_total
            items.append({
                'id': produit.id,
                'nom': produit.nom,
                'prix': float(produit.prix),
                'image': produit.image.url if produit.image else '',
                'quantite': qte,
                'sous_total': float(sous_total),
            })

        adresse = request.POST.get('adresse')
        phone = request.POST.get('phone')
        horaire = request.POST.get('horaire')
        payment_method = request.POST.get('payment_method')

        
        frais_livraison = 0 if total >= 60 else 7
        frais_service = round(total * 0.10, 2)
        total_general = total + frais_livraison + frais_service

        order_number = f"LG-{int(time.time())}-{random.randint(1000, 9999)}"

        commande = Commande.objects.create(
            numero_commande=order_number,
            client=request.user,
            montant_total=total_general,
            statut='En préparation',
            paiement_statut='EnAttente' if payment_method == 'cash' else 'Payé',
            adresse_livraison=adresse
        )

        for item in items:
            produit = Produit.objects.get(id=item['id'])
            LigneCommande.objects.create(
                commande=commande,
                produit=produit,
                quantite=item['quantite']
            )

        context = {
            'order_number': order_number,
            'items': items,
            'total': total,
            'frais_livraison': frais_livraison,
            'frais_service': frais_service,
            'total_general': total_general,
            'adresse': adresse,
            'phone': phone,
            'horaire': horaire,
            'payment_method': payment_method,
        }

        request.session['cart'] = {}
        request.session.modified = True

        return render(request, 'livrago/order_confirmation.html', context)
    else:
        return redirect('livrago:checkout')

# Mise a jour du nom d'utilisateur
@client_required
def update_username(request):
    if request.method == 'POST':
        new_username = request.POST.get('username')
        if new_username:
            if User.objects.filter(username=new_username).exclude(id=request.user.id).exists():
                return JsonResponse({'status': 'error', 'message': 'Ce nom d\'utilisateur est déjà pris.'})
            
            request.user.username = new_username
            request.user.save()
            return JsonResponse({'status': 'success', 'message': 'Nom d\'utilisateur mis à jour avec succès.'})
    return JsonResponse({'status': 'error', 'message': 'Requête invalide.'})

# Mise a jour de l'email
@client_required
def update_email(request):
    if request.method == 'POST':
        new_email = request.POST.get('email')
        if new_email:
            if User.objects.filter(email=new_email).exclude(id=request.user.id).exists():
                return JsonResponse({'status': 'error', 'message': 'Cet email est déjà utilisé.'})
            
            request.user.email = new_email
            request.user.save()
            return JsonResponse({'status': 'success', 'message': 'Email mis à jour avec succès.'})
    return JsonResponse({'status': 'error', 'message': 'Requête invalide.'})

# Mise a jour du numero de telephone
@client_required
def update_phone(request):
    if request.method == 'POST':
        new_phone = request.POST.get('phone')
        if new_phone:
            if User.objects.filter(phone=new_phone).exclude(id=request.user.id).exists():
                return JsonResponse({'status': 'error', 'message': 'Ce numéro de téléphone est déjà utilisé.'})
            
            request.user.phone = new_phone
            request.user.save()
            return JsonResponse({'status': 'success', 'message': 'Numéro de téléphone mis à jour avec succès.'})
    return JsonResponse({'status': 'error', 'message': 'Requête invalide.'})

# Mise a jour du mot de passe
@client_required
def update_password(request):
    if request.method == 'POST':
        current_password = request.POST.get('current_password')
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')
        
        if not request.user.check_password(current_password):
            return JsonResponse({'status': 'error', 'message': 'Mot de passe actuel incorrect.'})
        
        if new_password != confirm_password:
            return JsonResponse({'status': 'error', 'message': 'Les mots de passe ne correspondent pas.'})
        
        request.user.set_password(new_password)
        request.user.save()
        update_session_auth_hash(request, request.user)
        return JsonResponse({'status': 'success', 'message': 'Mot de passe mis à jour avec succès.'})
    return JsonResponse({'status': 'error', 'message': 'Requête invalide.'})

# Historique des commandes
@client_required
def past_orders(request):
    commandes = Commande.objects.filter(client=request.user).order_by('-date_commande')
    paginator = Paginator(commandes, 6) 
    page_number = request.GET.get('page')
    commandes_page = paginator.get_page(page_number)

    commandes_details = []
    for commande in commandes_page:
        lignes = LigneCommande.objects.filter(commande=commande)
        livraison = Livraison.objects.filter(commande=commande).first()
        commandes_details.append({
            'commande': commande,
            'lignes': lignes,
            'livraison': livraison
        })

    commandes_en_cours = [d for d in commandes_details if d['commande'].statut in ['En préparation', 'En livraison']]
    commandes_historiques = [d for d in commandes_details if d['commande'].statut not in ['En préparation', 'En livraison']]

    return render(request, 'livrago/past_orders.html', {
        'commandes_en_cours': commandes_en_cours,
        'commandes_historiques': commandes_historiques,
        'commandes_details': commandes_page,
    })

@client_required
def annuler_commande(request, numero_commande):
    try:
        commande = Commande.objects.get(numero_commande=numero_commande, client=request.user)
        
        # Vérifier si la commande peut être annulée (seulement si elle est en préparation)
        if commande.statut != 'En préparation':
            messages.error(request, "Cette commande ne peut plus être annulée.")
            return redirect('livrago:past_orders')
        
        # Mettre à jour le statut de la commande
        commande.statut = 'Annulée'
        commande.save()
        
        messages.success(request, "La commande a été annulée avec succès.")
    except Commande.DoesNotExist:
        messages.error(request, "Commande non trouvée.")
    
    return redirect('livrago:past_orders')

# Tableau de bord du livreur
@login_required(login_url='livrago:livreur_login')
def livreur_dashboard(request):
    if request.user.role != 'livreur':
        messages.error(request, 'Accès non autorisé.')
        return redirect('livrago:livreur_home')
    
    livraisons = Livraison.objects.filter(livreur=request.user).order_by('-commande__date_livraison')
    
    context = {
        'livreur': request.user,
        'livraisons': livraisons,
        'livraisons_en_cours': livraisons.filter(statut='EnCours'),
        'livraisons_terminees': livraisons.filter(statut='Livree'),
    }
    return render(request, 'livrago/livreur/dashboard.html', context)

# Page d'acceuil du livreur
def livreur_home(request):
    return render(request, 'livrago/livreur/home.html')

# Connexion du livreur
def livreur_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        # Vérifier si l'utilisateur existe déjà dans la session
        if request.user.is_authenticated:
            auth_logout(request)
            messages.info(request, "Session précédente fermée.")
        
        # Authentifier l'utilisateur
        user = authenticate(request, username=username, password=password)
        
        if user is not None and user.role == 'livreur':
            # Créer une nouvelle session
            auth_login(request, user)
            # Forcer la mise à jour de la session
            request.session.modified = True
            messages.success(request, "Connexion réussie !")
            return redirect('livrago:livreur_dashboard')
        else:
            messages.error(request, "Nom d'utilisateur ou mot de passe incorrect, ou vous n'êtes pas un livreur.")
    
    return render(request, 'livrago/livreur/login.html')

# Inscription d'un nouveau livreur
def livreur_register(request):
    if request.method == 'POST':
        form = LivreurRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            auth_login(request, user)
            messages.success(request, 'Inscription réussie ! Bienvenue sur LivraGo.')
            return redirect('livrago:livreur_login')
    else:
        form = LivreurRegisterForm()
    return render(request, 'livrago/livreur/register.html', {'form': form})

# Profil du livreur avec ses statistiques
@livreur_required
def livreur_profile(request):
    # Calculer les statistiques du livreur
    livraisons = Livraison.objects.filter(livreur=request.user)
    livraisons_terminees = livraisons.filter(statut='Livree')
    
    # Calculer les gains totaux
    gains_totaux = sum(livraison.commande.montant_total * Decimal('0.8') for livraison in livraisons_terminees)  # 80% du montant de la commande
    
    context = {
        'user': request.user,
        'gains_totaux': round(gains_totaux, 2),
    }
    return render(request, 'livrago/livreur/livreur_profile.html', context)

# Mise a jour du nom d'utilisateur du livreur
@livreur_required
def livreur_update_username(request):
    if request.method == 'POST':
        new_username = request.POST.get('username')
        if new_username:
            if User.objects.filter(username=new_username).exclude(id=request.user.id).exists():
                return JsonResponse({'status': 'error', 'message': 'Ce nom d\'utilisateur est déjà pris.'})
            
            request.user.username = new_username
            request.user.save()
            return JsonResponse({'status': 'success', 'message': 'Nom d\'utilisateur mis à jour avec succès.'})
    return JsonResponse({'status': 'error', 'message': 'Requête invalide.'})

# Mise a jour de l'email du livreur
@livreur_required
def livreur_update_email(request):
    if request.method == 'POST':
        new_email = request.POST.get('email')
        if new_email:
            if User.objects.filter(email=new_email).exclude(id=request.user.id).exists():
                return JsonResponse({'status': 'error', 'message': 'Cet email est déjà utilisé.'})
            
            request.user.email = new_email
            request.user.save()
            return JsonResponse({'status': 'success', 'message': 'Email mis à jour avec succès.'})
    return JsonResponse({'status': 'error', 'message': 'Requête invalide.'})

# Mise a jour du numero de telephone du livreur
@livreur_required
def livreur_update_phone(request):
    if request.method == 'POST':
        new_phone = request.POST.get('phone')
        if new_phone:
            if User.objects.filter(phone=new_phone).exclude(id=request.user.id).exists():
                return JsonResponse({'status': 'error', 'message': 'Ce numéro de téléphone est déjà utilisé.'})
            
            request.user.phone = new_phone
            request.user.save()
            return JsonResponse({'status': 'success', 'message': 'Numéro de téléphone mis à jour avec succès.'})
    return JsonResponse({'status': 'error', 'message': 'Requête invalide.'})

# Mise a jour du mot de passe du livreur
@livreur_required
def livreur_update_password(request):
    if request.method == 'POST':
        current_password = request.POST.get('current_password')
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')
        
        if not request.user.check_password(current_password):
            return JsonResponse({'status': 'error', 'message': 'Mot de passe actuel incorrect.'})
        
        if new_password != confirm_password:
            return JsonResponse({'status': 'error', 'message': 'Les mots de passe ne correspondent pas.'})
        
        request.user.set_password(new_password)
        request.user.save()
        update_session_auth_hash(request, request.user)
        return JsonResponse({'status': 'success', 'message': 'Mot de passe mis à jour avec succès.'})
    return JsonResponse({'status': 'error', 'message': 'Requête invalide.'})

# Changer la disponibilite du livreur
@livreur_required
@require_POST
def toggle_availability(request):
    try:
        livreur = request.user
        # Sauvegarder l'ancien état pour le log
        ancien_etat = livreur.is_available
        # Inverser l'état
        livreur.is_available = not livreur.is_available
        # Sauvegarder explicitement
        livreur.save(update_fields=['is_available'])
        
        # Log pour le débogage
        messages.info(request, f"État de disponibilité changé de {ancien_etat} à {livreur.is_available}")
        
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'is_available': livreur.is_available,
                'label': "Disponible" if livreur.is_available else "Indisponible"
            })
        
        if livreur.is_available:
            messages.success(request, "Vous êtes maintenant disponible pour les livraisons.")
        else:
            messages.info(request, "Vous êtes maintenant indisponible pour les livraisons.")
        
        return redirect('livrago:livreur_dashboard')
    except Exception as e:
        messages.error(request, f"Erreur lors du changement de disponibilité : {str(e)}")
        return redirect('livrago:livreur_dashboard')

# Liste des livraisons du livreur
@livreur_required
def livreur_livraisons(request):
    # Vérifier si le livreur a une livraison en cours
    livraison_en_cours = Livraison.objects.filter(
        livreur=request.user,
        statut__in=['EnCours', 'Affecte']
    ).first()

    # Récupérer les nouvelles propositions de livraison
    nouvelles_livraisons = []
    if request.user.is_available:
        # Récupérer toutes les livraisons disponibles
        livraisons_disponibles = list(Livraison.objects.filter(
            livreur=None,
            statut='EnAttenteAffectation'
        ).select_related('commande', 'commande__client'))
        
        if livraisons_disponibles:
            nouvelle_livraison = random.choice(livraisons_disponibles)
            nouvelles_livraisons = [nouvelle_livraison]
            
            # Ajouter un message si le livreur a une livraison en cours
            if livraison_en_cours:
                messages.warning(request, "Vous avez une livraison en cours. Terminez-la avant d'en accepter une nouvelle.")

    # Récupérer l'historique des livraisons terminées du livreur
    livraisons = Livraison.objects.filter(
        livreur=request.user,
        statut='Livree'
    ).select_related('commande', 'commande__client').order_by('-commande__date_livraison')

    context = {
        'nouvelles_livraisons': nouvelles_livraisons,
        'livraisons': livraisons,
        'is_available': request.user.is_available,
        'livraison_en_cours': livraison_en_cours is not None,
        'livraison_actuelle': livraison_en_cours,
    }
    return render(request, 'livrago/livreur/livraisons.html', context)

# Marquer une livraison comme livrée
@livreur_required
@require_POST
def marquer_livree(request, livraison_id):
    livraison = get_object_or_404(Livraison, id=livraison_id, livreur=request.user, statut__in=['EnCours', 'Affecte'])
    
    # Mettre à jour la livraison
    livraison.statut = 'Livree'
    livraison.save()

    # Mettre à jour la commande
    commande = livraison.commande
    commande.statut = 'Livrée'
    commande.date_livraison = timezone.now()  # Set the delivery date
    commande.save()
    
    # Ajouter des messages de débogage
    messages.info(request, f"Date de livraison enregistrée : {commande.date_livraison}")
    
    # Réactiver la disponibilité du livreur
    request.user.is_available = True
    request.user.save()
    
    messages.success(request, "Livraison marquée comme terminée avec succès !")
    return redirect('livrago:livreur_livraisons')

# Decliner une livraison et en proposer une autre
@livreur_required
@require_POST
def decliner_livraison(request, livraison_id):
    # Récupérer une nouvelle proposition
    nouvelle_livraison = Livraison.objects.filter(
        livreur=None,
        statut='EnAttenteAffectation'
    ).select_related('commande', 'commande__client').order_by('?').first()
    
    if nouvelle_livraison:
        return JsonResponse({
            'success': True,
            'livraison': {
                'id': nouvelle_livraison.id,
                'numero_commande': nouvelle_livraison.commande.numero_commande,
                'adresse': nouvelle_livraison.adresse_livraison,
                'date': nouvelle_livraison.date_livraison.strftime('%d/%m/%Y %H:%M') if nouvelle_livraison.date_livraison else None,
                'montant': float(nouvelle_livraison.commande.montant_total)
            }
        })
    else:
        return JsonResponse({
            'success': False,
            'message': 'Aucune nouvelle proposition disponible'
        })

# Accepter une livraison
@livreur_required
@require_POST
def accepter_livraison(request, livraison_id):
    # Vérifier si le livreur a déjà une livraison en cours
    if Livraison.objects.filter(livreur=request.user, statut__in=['EnCours', 'Affecte']).exists():
        messages.error(request, "Vous avez déjà une livraison en cours. Terminez-la avant d'en accepter une nouvelle.")
        return redirect('livrago:livreur_livraisons')

    livraison = get_object_or_404(Livraison, id=livraison_id, livreur=None, statut='EnAttenteAffectation')
    
    # Mettre à jour la livraison
    livraison.livreur = request.user
    livraison.statut = 'Affecte'
    livraison.save()
    
    # Mettre à jour la disponibilité du livreur
    request.user.is_available = False
    request.user.save()
    
    messages.success(request, "Livraison acceptée avec succès !")
    return redirect('livrago:livreur_livraisons')

@require_GET
def check_user_role(request):
    if request.user.is_authenticated:
        return JsonResponse({
            'is_authenticated': True,
            'role': request.user.role
        })
    return JsonResponse({
        'is_authenticated': False,
        'role': None
    })

@require_POST
@csrf_exempt
def set_checkout_intent(request):
    request.session['checkout_intent'] = True
    request.session.modified = True
    return JsonResponse({'success': True})

def test_routing_view(request):
    """
    Vue de demonstration pour le routing Neo4j.
    Permet de simuler une position de recuperation et de trouver le livreur le plus proche.
    """
    context = {}
    if request.method == 'POST':
        try:
            lat = float(request.POST.get('lat', 33.5731))
            lon = float(request.POST.get('lon', -7.5898))
            
            livreur_node, distance = find_nearest_livreur(lat, lon)
            
            context['simulated_lat'] = lat
            context['simulated_lon'] = lon
            
            if livreur_node:
                context['livreur'] = livreur_node
                context['distance'] = round(distance, 4)
                # Tenter de recuperer l'objet User Django correspond
                try:
                    user_django = User.objects.get(username=livreur_node.username)
                    context['livreur_django'] = user_django
                except User.DoesNotExist:
                    pass
            else:
                context['error'] = "Aucun livreur disponible trouvé (Vérifiez qu'ils ont role='livreur' et is_available=1 dans Neo4j)."
                
        except ValueError:
            context['error'] = "Coordonnées invalides."

    return render(request, 'livrago/test_routing.html', context)

def api_product_detail(request, product_id):
    """
    API pour retourner les details du produit et les recommandations Neo4j en JSON.
    Pour le modal (popup).
    """
    try:
        produit = Produit.objects.get(id=product_id)
        
        # Recommandations Neo4j
        recommendations = []
        try:
             # 1. Tenter la recommandation collaborative (Clients qui ont acheté ça...)
            print(f"DEBUG: Querying recos for '{produit.nom}'")
            recommendations = get_collaborative_filtering_recos(produit.nom, limit=3)
            print(f"DEBUG: Recos found: {len(recommendations)}")
            
            # 2. Si pas assez de résultats, compléter avec BOUGHT_WITH (Item-based)
            if len(recommendations) < 3:
                seen_ids = [r['id'] for r in recommendations]
                
                # Fetch Neo4j nodes
                item_based_nodes = get_similar_products(produit.nom, limit=10)
                # Maps node names to Django objects for details
                node_names = [n.name for n in item_based_nodes]
                products_db = Produit.objects.filter(nom__in=node_names)
                products_map = {p.nom: p for p in products_db}

                for node in item_based_nodes:
                    if node.name in products_map:
                        p_db = products_map[node.name]
                        # Avoid duplicates
                        if p_db.id not in seen_ids and p_db.id != produit.id:
                            recommendations.append({
                                'id': p_db.id,
                                'nom': p_db.nom,
                                'prix': float(p_db.prix),
                                'image': p_db.image.url if p_db.image else "",
                                'category': p_db.categorie
                            })
                            seen_ids.append(p_db.id)
                            if len(recommendations) >= 3:
                                break

        except Exception as e:
            print(f"Erreur Recommandation Mixte: {e}")

        # 3. Fallback catégorie (si toujours vide ou insuffisant)
        # Note: On pourrait aussi compléter si < 3, mais pour l'instant fallback total si vide
        if not recommendations:
            cat_products = Produit.objects.filter(categorie=produit.categorie).exclude(id=produit.id).order_by('?')[:3]
            for p in cat_products:
                recommendations.append({
                    'id': p.id,
                    'nom': p.nom,
                    'prix': float(p.prix),
                    'image': p.image.url if p.image else '',
                    'category': p.categorie
                })
        
        recom_data = recommendations

        
        data = {
            'id': produit.id,
            'nom': produit.nom,
            'prix': str(produit.prix),
            'description': produit.description,
            'categorie': produit.categorie,
            'image': produit.image.url if produit.image else "",
            'recommendations': recom_data
        }
        return JsonResponse(data)
    except Produit.DoesNotExist:
        return JsonResponse({'error': 'Produit non trouvé'}, status=404)


