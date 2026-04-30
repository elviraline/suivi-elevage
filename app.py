from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from datetime import datetime, timedelta
import json

app = Flask(__name__)
app.secret_key = 'ma_cle_secrete_pour_application_elevage_cameroun_2024'

# ==================== INITIALISATION DE LA BASE DE DONNEES ====================

def init_db():
    conn = sqlite3.connect('ferme.db')
    c = conn.cursor()
    
    # Table des utilisateurs (éleveurs)
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nom TEXT NOT NULL,
        prenom TEXT,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        telephone TEXT,
        region TEXT,
        type_elevage TEXT,
        ferme_nom TEXT,
        date_inscription TIMESTAMP
    )''')
    
    # Table des observations sanitaires
    c.execute('''CREATE TABLE IF NOT EXISTS observations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        animal_id TEXT NOT NULL,
        type_elevage TEXT NOT NULL,
        temperature REAL,
        comportement TEXT,
        alimentation TEXT,
        symptomes TEXT,
        maladie_suspectee TEXT,
        traitement TEXT,
        alerte INTEGER DEFAULT 0,
        date_observation TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users (id)
    )''')
    
    # Table des pesées (croissance)
    c.execute('''CREATE TABLE IF NOT EXISTS pesees (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        animal_id TEXT NOT NULL,
        poids REAL NOT NULL,
        age_jours INTEGER,
        date_pesee TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users (id)
    )''')
    
    # Table de reproduction
    c.execute('''CREATE TABLE IF NOT EXISTS reproductions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        animal_id TEXT NOT NULL,
        evenement TEXT,
        date_evenement TIMESTAMP,
        nombre_petits INTEGER,
        complications TEXT,
        FOREIGN KEY (user_id) REFERENCES users (id)
    )''')
    
    # Table des signalements maladies (alertes épidémio)
    c.execute('''CREATE TABLE IF NOT EXISTS signalements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        maladie TEXT NOT NULL,
        nb_malades INTEGER,
        nb_morts INTEGER,
        date_signalement TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users (id)
    )''')
    
    conn.commit()
    conn.close()

# ==================== PAGES PRINCIPALES ====================

@app.route('/')
def home():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('home.html')

@app.route('/inscription', methods=['GET', 'POST'])
def inscription():
    if request.method == 'POST':
        nom = request.form['nom']
        prenom = request.form.get('prenom', '')
        email = request.form['email']
        password = generate_password_hash(request.form['password'])
        telephone = request.form.get('telephone', '')
        region = request.form['region']
        type_elevage = request.form.get('type_elevage', '')
        ferme_nom = request.form.get('ferme_nom', '')
        
        conn = sqlite3.connect('ferme.db')
        c = conn.cursor()
        try:
            c.execute('''INSERT INTO users (nom, prenom, email, password, telephone, region, type_elevage, ferme_nom, date_inscription)
                         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                      (nom, prenom, email, password, telephone, region, type_elevage, ferme_nom, datetime.now()))
            conn.commit()
            conn.close()
            return redirect(url_for('connexion'))
        except sqlite3.IntegrityError:
            conn.close()
            return "Cet email est déjà utilisé"
    return render_template('inscription.html')

@app.route('/connexion', methods=['GET', 'POST'])
def connexion():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        conn = sqlite3.connect('ferme.db')
        c = conn.cursor()
        c.execute('SELECT id, nom, password FROM users WHERE email = ?', (email,))
        user = c.fetchone()
        conn.close()
        
        if user and check_password_hash(user[2], password):
            session['user_id'] = user[0]
            session['nom'] = user[1]
            return redirect(url_for('dashboard'))
        return "Email ou mot de passe incorrect"
    return render_template('connexion.html')

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('connexion'))
    return render_template('dashboard.html', nom=session.get('nom', 'Éleveur'))

@app.route('/deconnexion')
def deconnexion():
    session.clear()
    return redirect(url_for('home'))

# ==================== API OBSERVATIONS ====================

@app.route('/api/observation', methods=['POST'])
def api_observation():
    if 'user_id' not in session:
        return jsonify({'error': 'Non authentifié'}), 401
    
    data = request.json
    seuils = {'bovin': {'min': 38.0, 'max': 39.5}, 'caprin': {'min': 38.5, 'max': 40.0},
              'ovin': {'min': 38.5, 'max': 40.0}, 'porcin': {'min': 38.5, 'max': 39.5},
              'avicole': {'min': 40.5, 'max': 42.0}}
    
    temp = float(data['temperature'])
    type_e = data['type_elevage']
    alerte = 0
    if temp > seuils.get(type_e, seuils['bovin'])['max'] or temp < seuils.get(type_e, seuils['bovin'])['min']:
        alerte = 1
    
    conn = sqlite3.connect('ferme.db')
    c = conn.cursor()
    c.execute('''INSERT INTO observations 
                 (user_id, animal_id, type_elevage, temperature, comportement, alimentation, 
                  symptomes, maladie_suspectee, traitement, alerte, date_observation)
                 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
              (session['user_id'], data['animal_id'].upper(), data['type_elevage'],
               data['temperature'], data.get('comportement', 'normal'), data.get('alimentation', 'normale'),
               data.get('symptomes', ''), data.get('maladie_suspectee', ''), data.get('traitement', ''),
               alerte, datetime.now()))
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'alerte': alerte})

@app.route('/api/observations', methods=['GET'])
def api_observations():
    if 'user_id' not in session:
        return jsonify([])
    
    conn = sqlite3.connect('ferme.db')
    c = conn.cursor()
    c.execute('''SELECT animal_id, type_elevage, temperature, symptomes, alerte, date_observation
                 FROM observations WHERE user_id = ? ORDER BY date_observation DESC LIMIT 50''',
              (session['user_id'],))
    observations = []
    for row in c.fetchall():
        observations.append({
            'animal_id': row[0], 'type_elevage': row[1], 'temperature': row[2],
            'symptomes': row[3], 'alerte': row[4], 'date': row[5]
        })
    conn.close()
    return jsonify(observations)

# ==================== API STATISTIQUES ====================

@app.route('/api/stats', methods=['GET'])
def api_stats():
    if 'user_id' not in session:
        return jsonify({})
    
    conn = sqlite3.connect('ferme.db')
    c = conn.cursor()
    
    c.execute('SELECT COUNT(*) FROM observations WHERE user_id = ?', (session['user_id'],))
    total_obs = c.fetchone()[0]
    
    c.execute('SELECT COUNT(*) FROM observations WHERE user_id = ? AND alerte = 1', (session['user_id'],))
    alertes_7j = c.fetchone()[0]
    
    c.execute('SELECT COUNT(DISTINCT animal_id) FROM observations WHERE user_id = ?', (session['user_id'],))
    total_animaux = c.fetchone()[0]
    
    conn.close()
    return jsonify({'total_observations': total_obs, 'alertes_7j': alertes_7j, 'total_animaux': total_animaux})

# ==================== API CROISSANCE ====================

@app.route('/api/pesee', methods=['POST'])
def api_pesee():
    if 'user_id' not in session:
        return jsonify({'error': 'Non authentifié'}), 401
    
    data = request.json
    
    conn = sqlite3.connect('ferme.db')
    c = conn.cursor()
    
    # Récupérer la dernière pesée
    c.execute('SELECT poids, date_pesee FROM pesees WHERE user_id = ? AND animal_id = ? ORDER BY date_pesee DESC LIMIT 1',
              (session['user_id'], data['animal_id'].upper()))
    derniere = c.fetchone()
    
    # Insérer nouvelle pesée
    c.execute('''INSERT INTO pesees (user_id, animal_id, poids, age_jours, date_pesee)
                 VALUES (?, ?, ?, ?, ?)''',
              (session['user_id'], data['animal_id'].upper(), data['poids'],
               data.get('age_jours'), datetime.now()))
    
    gmq = None
    if derniere:
        jours = (datetime.now() - datetime.strptime(derniere[1], '%Y-%m-%d %H:%M:%S.%f')).days
        if jours > 0:
            gmq = round((data['poids'] - derniere[0]) / jours, 3)
    
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'gmq': gmq})

# ==================== API REPRODUCTION ====================

@app.route('/api/reproduction', methods=['POST'])
def api_reproduction():
    if 'user_id' not in session:
        return jsonify({'error': 'Non authentifié'}), 401
    
    data = request.json
    
    conn = sqlite3.connect('ferme.db')
    c = conn.cursor()
    c.execute('''INSERT INTO reproductions (user_id, animal_id, evenement, date_evenement, nombre_petits, complications)
                 VALUES (?, ?, ?, ?, ?, ?)''',
              (session['user_id'], data['animal_id'].upper(), data['evenement'],
               data.get('date') or datetime.now(), data.get('nombre_petits'), data.get('complications')))
    conn.commit()
    conn.close()
    
    return jsonify({'success': True})

# ==================== API ALERTES EPIDEMIO ====================

@app.route('/api/signalement', methods=['POST'])
def api_signalement():
    if 'user_id' not in session:
        return jsonify({'error': 'Non authentifié'}), 401
    
    data = request.json
    
    conn = sqlite3.connect('ferme.db')
    c = conn.cursor()
    c.execute('''INSERT INTO signalements (user_id, maladie, nb_malades, nb_morts, date_signalement)
                 VALUES (?, ?, ?, ?, ?)''',
              (session['user_id'], data['maladie'], data['nb_malades'], data['nb_morts'], datetime.now()))
    
    # Compter les signalements pour cette maladie
    c.execute('SELECT COUNT(*) FROM signalements WHERE maladie = ?', (data['maladie'],))
    count = c.fetchone()[0]
    conn.commit()
    conn.close()
    
    seuil_atteint = count >= 3
    message = "✅ Signalement enregistré"
    if seuil_atteint:
        message = f"🚨 ALERTE ÉPIDÉMIQUE ! {data['maladie']} a été signalée {count} fois ! Consultez un vétérinaire."
    
    return jsonify({'success': True, 'message': message, 'seuil_atteint': seuil_atteint})

@app.route('/api/alertes', methods=['GET'])
def api_alertes():
    if 'user_id' not in session:
        return jsonify([])
    
    conn = sqlite3.connect('ferme.db')
    c = conn.cursor()
    c.execute('''SELECT maladie, COUNT(*) as nb, MAX(date_signalement) as dernier
                 FROM signalements 
                 GROUP BY maladie 
                 HAVING COUNT(*) >= 3
                 ORDER BY nb DESC''')
    alertes = []
    for row in c.fetchall():
        alertes.append({'maladie': row[0], 'nb_signalements': row[1], 'dernier': row[2]})
    conn.close()
    return jsonify(alertes)

# ==================== API METEO ====================

@app.route('/api/meteo', methods=['GET'])
def api_meteo():
    # Simuler la météo (vous pouvez remplacer par une API réelle plus tard)
    return jsonify({
        'temperature': 32,
        'humidite': 65,
        'pluie': 0,
        'conseil_eau': '💧 Hydratation normale. Maintenir l\'eau propre et fraîche.',
        'conseil_alimentation': '🍽️ Alimentation normale. Vérifiez la qualité du fourrage.'
    })

# ==================== API TRAITEMENTS SUGGERES ====================

@app.route('/api/traitements', methods=['POST'])
def api_traitements():
    data = request.json
    symptome = data.get('symptome', '')
    type_elevage = data.get('type_elevage', 'bovin')
    
    traitements = {
        'toux': {'bovin': 'Oxytétracycline 10-20 mg/kg IM', 'caprin': 'Tylosine 10 mg/kg', 'avicole': 'Tylosine dans l\'eau'},
        'diarrhee': {'bovin': 'Sulfamides + électrolytes', 'caprin': 'Amprolium + électrolytes', 'porcin': 'Apramycine'},
        'boiterie': {'bovin': 'Pédiluve + antibiotique', 'ovin': 'Pénicilline + pédiluve'},
        'fievre': {'bovin': 'Flunixine + antibiotique', 'porcin': 'Paracétamol + isolement', 'avicole': 'Aspirine soluble'}
    }
    
    traitement = traitements.get(symptome, {}).get(type_elevage, 'Consultez un vétérinaire')
    
    return jsonify({'success': True, 'traitement': traitement, 'symptome': symptome})

# ==================== LANCEMENT DE L'APPLICATION ====================

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)