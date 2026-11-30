# 4a-isi-projet-back

Au cas où tu aimerais avoir un bon visuel de ce fichier et que tu es sur VS Code, fais cette combinaison: Ctrl + Shift + V

## Lancer le back

```bash
git clone --recurse-submodules https://github.com/Styvy005/4a-isi-projet-back.git   # récupère aussi db/ et front/
cd 4a-isi-projet-back
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python3 scripts/init_db.py --seed                    # construit data/Pol-eat-heck.db avec les données de test
python3 db/create_admin.py data/Pol-eat-heck.db      # crée un compte administrateur
uvicorn app.main:app --reload                         # lance le serveur sur http://localhost:8000
pytest                                                # lance les tests (sur une base temporaire)
```

Le site du front est servi sur `http://localhost:8000/`.

**Adresse de base** : `http://localhost:8000/api`
**Adresse de la documentation de l'API** : `http://localhost:8000/docs`
**Format** : JSON partout, sauf la connexion (formulaire). Dates : `"AAAA-MM-JJ"`.
**Token** : obtenu avec `/auth/login`, valable 60 min, envoyé dans `Authorization: Bearer <token>`.
**Erreurs** : le body est `{"detail": "message"}`.

| Code commun | Sens |
|---|---|
| 401 | token absent, invalide ou expiré : retour à la connexion |
| 403 | compte bloqué, ou route réservée aux admins |
| 422 | données envoyées mal formées (champ manquant, mauvais type) |

## Objets renvoyés

| Objet | Contenu |
|---|---|
| User | `{"id": number, "username": string, "role": "USER"\|"ADMIN", "is_blocked": bool, "created_at": string}` |
| Produit | `{"id": number, "name": string, "description": string\|null, "price": number, "stock": number, "is_available": bool}` |
| Menu | `{"id": number, "name": string, "description": string\|null, "availability_type": "DAY"\|"WEEK", "start_date": date, "end_date": date, "is_active": bool, "products": [{"product_id": number, "name": string, "quantity": number}]}` |
| Fermeture | `{"id": number, "closure_date": date, "reason": string\|null}` |
| Commande | `{"id": number, "user_id": number, "created_at": string, "pickup_date": date, "status": "RESERVED"\|"COMPLETED"\|"NO_SHOW"\|"CANCELLED", "items": [{"product_id": number, "quantity": number, "unit_price": number}]}` |

---

## Comptes

### Créer un compte
| Requête client | |
|---|---|
| URL / Méthode | `POST /auth/register` |
| Authorization | aucune |
| Body | `{"username": string}` (3 à 30 caractères) |
| **Réponse serveur** | |
| Codes | 201 : compte créé<br>409 : nom d'utilisateur déjà pris |
| Body | User + `"generated_password": string` (donné une seule fois, à afficher) |

### Se connecter
| Requête client | |
|---|---|
| URL / Méthode | `POST /auth/login` |
| Authorization | aucune |
| Body | **formulaire** `application/x-www-form-urlencoded` : `username`, `password` |
| **Réponse serveur** | |
| Codes | 200 : connecté<br>401 : identifiants incorrects<br>403 : compte bloqué |
| Body | `{"access_token": string, "token_type": "bearer"}` |

### Qui suis-je
| Requête client | |
|---|---|
| URL / Méthode | `GET /auth/me` |
| Authorization | Bearer `<token>` |
| **Réponse serveur** | |
| Codes | 200 |
| Body | User (le `role` dit s'il faut afficher la partie admin) |

### Changer son mot de passe
| Requête client | |
|---|---|
| URL / Méthode | `PATCH /auth/me/password` |
| Authorization | Bearer `<token>` |
| Body | `{"old_password": string, "new_password": string}` |
| **Réponse serveur** | |
| Codes | 204 : changé (pas de body)<br>400 : ancien mot de passe faux, ou nouveau < 8 caractères |

---

## Produits

### Lister les produits
| Requête client | |
|---|---|
| URL / Méthode | `GET /products` ou `GET /products?disponibles=true` |
| Authorization | aucune |
| **Réponse serveur** | |
| Codes | 200 |
| Body | `[Produit, ...]` |

### Un produit
| Requête client | |
|---|---|
| URL / Méthode | `GET /products/<id>` |
| Authorization | aucune |
| **Réponse serveur** | |
| Codes | 200<br>404 : produit introuvable |
| Body | Produit |

### Créer un produit (admin)
| Requête client | |
|---|---|
| URL / Méthode | `POST /products` |
| Authorization | Bearer `<token admin>` |
| Body | `{"name": string, "price": number, "description"?: string, "stock"?: number, "is_available"?: bool}` |
| **Réponse serveur** | |
| Codes | 201 : créé |
| Body | Produit |

### Modifier un produit (admin)
| Requête client | |
|---|---|
| URL / Méthode | `PATCH /products/<id>` |
| Authorization | Bearer `<token admin>` |
| Body | seulement les champs à changer, ex. `{"stock": 30}` |
| **Réponse serveur** | |
| Codes | 200<br>404 : produit introuvable |
| Body | Produit |

### Supprimer un produit (admin)
| Requête client | |
|---|---|
| URL / Méthode | `DELETE /products/<id>` |
| Authorization | Bearer `<token admin>` |
| **Réponse serveur** | |
| Codes | 204 : supprimé<br>404 : introuvable<br>409 : déjà commandé, le passer plutôt `is_available: false` |

---

## Menus

### Lister les menus
| Requête client | |
|---|---|
| URL / Méthode | `GET /menus` ou `GET /menus?jour=AAAA-MM-JJ` (menus servis ce jour) |
| Authorization | aucune |
| **Réponse serveur** | |
| Codes | 200 |
| Body | `[Menu, ...]` |

### Un menu
| Requête client | |
|---|---|
| URL / Méthode | `GET /menus/<id>` |
| Authorization | aucune |
| **Réponse serveur** | |
| Codes | 200<br>404 : menu introuvable |
| Body | Menu |

### Créer un menu (admin)
| Requête client | |
|---|---|
| URL / Méthode | `POST /menus` |
| Authorization | Bearer `<token admin>` |
| Body | `{"name": string, "availability_type": "DAY"\|"WEEK", "start_date": date, "end_date": date, "description"?: string, "is_active"?: bool, "products": [{"product_id": number, "quantity": number}]}` |
| **Réponse serveur** | |
| Codes | 201 : créé<br>400 : end_date avant start_date<br>404 : un produit n'existe pas |
| Body | Menu |

### Modifier un menu (admin)
| Requête client | |
|---|---|
| URL / Méthode | `PATCH /menus/<id>` |
| Authorization | Bearer `<token admin>` |
| Body | champs à changer parmi `name`, `description`, `availability_type`, `start_date`, `end_date`, `is_active` |
| **Réponse serveur** | |
| Codes | 200<br>400 : end_date avant start_date<br>404 : menu introuvable |
| Body | Menu |

### Supprimer un menu (admin)
| Requête client | |
|---|---|
| URL / Méthode | `DELETE /menus/<id>` |
| Authorization | Bearer `<token admin>` |
| **Réponse serveur** | |
| Codes | 204 : supprimé<br>404 : menu introuvable |

---

## Jours de fermeture

### Lister les jours fermés
| Requête client | |
|---|---|
| URL / Méthode | `GET /closures` |
| Authorization | aucune |
| **Réponse serveur** | |
| Codes | 200 |
| Body | `[Fermeture, ...]` triés par date |

### Fermer un jour (admin)
| Requête client | |
|---|---|
| URL / Méthode | `POST /closures` |
| Authorization | Bearer `<token admin>` |
| Body | `{"closure_date": date, "reason"?: string}` |
| **Réponse serveur** | |
| Codes | 201 : ajouté<br>409 : ce jour est déjà fermé |
| Body | Fermeture |

### Rouvrir un jour (admin)
| Requête client | |
|---|---|
| URL / Méthode | `DELETE /closures/<id>` |
| Authorization | Bearer `<token admin>` |
| **Réponse serveur** | |
| Codes | 204 : rouvert<br>404 : jour introuvable |

---

## Commandes

### Passer une commande
| Requête client | |
|---|---|
| URL / Méthode | `POST /orders` |
| Authorization | Bearer `<token>` |
| Body | `{"pickup_date": date, "items": [{"product_id": number, "quantity": number}], "menus": [{"menu_id": number, "quantity": number}]}` (`items` et `menus` facultatifs, mais pas tous les deux vides) |
| **Réponse serveur** | |
| Codes | 201 : commande réservée<br>400 : date passée, commande vide, ou menu pas servi ce jour<br>404 : menu ou produit introuvable<br>409 : refusée par la base (compte bloqué, jour fermé, stock insuffisant), le message est dans `detail` |
| Body | Commande (un menu y apparaît sous forme de ses produits) |

### Mes commandes
| Requête client | |
|---|---|
| URL / Méthode | `GET /orders/me` |
| Authorization | Bearer `<token>` |
| **Réponse serveur** | |
| Codes | 200 |
| Body | `[Commande, ...]` triées par date de retrait |

### Annuler ma commande
| Requête client | |
|---|---|
| URL / Méthode | `PATCH /orders/<id>/cancel` |
| Authorization | Bearer `<token>` |
| **Réponse serveur** | |
| Codes | 200 : annulée, le stock est rendu<br>400 : la commande n'est plus RESERVED<br>404 : commande introuvable ou pas à moi |
| Body | Commande |

### Toutes les commandes (admin)
| Requête client | |
|---|---|
| URL / Méthode | `GET /orders` ou `GET /orders?jour=AAAA-MM-JJ` |
| Authorization | Bearer `<token admin>` |
| **Réponse serveur** | |
| Codes | 200 |
| Body | `[Commande, ...]` |

### Changer le statut d'une commande (admin)
| Requête client | |
|---|---|
| URL / Méthode | `PATCH /orders/<id>/status` |
| Authorization | Bearer `<token admin>` |
| Body | `{"status": "COMPLETED"\|"NO_SHOW"\|"RESERVED"\|"CANCELLED"}` |
| **Réponse serveur** | |
| Codes | 200<br>404 : commande introuvable |
| Body | Commande |

---

## Administration des comptes

### Lister les comptes (admin)
| Requête client | |
|---|---|
| URL / Méthode | `GET /users` |
| Authorization | Bearer `<token admin>` |
| **Réponse serveur** | |
| Codes | 200 |
| Body | `[User, ...]` |

### Bloquer ou débloquer un compte (admin)
| Requête client | |
|---|---|
| URL / Méthode | `PATCH /users/<id>/block` |
| Authorization | Bearer `<token admin>` |
| Body | `{"is_blocked": bool}` |
| **Réponse serveur** | |
| Codes | 200<br>400 : impossible de se bloquer soi-même<br>404 : compte introuvable |
| Body | User |
