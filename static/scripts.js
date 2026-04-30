// Gestion de l'authentification
async function checkSession() {
    try {
        const response = await fetch('/api/session');
        const data = await response.json();
        
        if (data.authentifie) {
            localStorage.setItem('eleveur', JSON.stringify(data));
            document.getElementById('appContainer').style.display = 'grid';
            document.getElementById('dashboardContainer').style.display = 'block';
            document.getElementById('authLinks').innerHTML = `<span>👋 ${data.nom}</span><button class="btn-deconnexion" onclick="deconnexion()">Déconnexion</button>`;
            loadMeteo();
            loadAlertesEpidemio();
            loadStats();
            loadObservations();
            return true;
        } else {
            document.getElementById('appContainer').style.display = 'none';
            document.getElementById('dashboardContainer').style.display = 'none';
            document.getElementById('authLinks').innerHTML = `<a href="/inscription" class="nav-link">Inscription</a><a href="/connexion" class="nav-link">Connexion</a>`;
            return false;
        }
    } catch(e) { return false; }
}

async function deconnexion() {
    await fetch('/api/deconnexion', { method: 'POST' });
    localStorage.removeItem('eleveur');
    window.location.href = '/';
}

// Inscription
if (document.getElementById('inscriptionForm')) {
    document.getElementById('inscriptionForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const data = {
            nom: document.getElementById('nom').value,
            prenom: document.getElementById('prenom').value,
            email: document.getElementById('email').value,
            mot_de_passe: document.getElementById('password').value,
            telephone: document.getElementById('telephone').value,
            region: document.getElementById('region').value,
            type_elevage: document.getElementById('type_elevage').value,
            ferme_nom: document.getElementById('ferme_nom').value
        };
        const response = await fetch('/api/inscription', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(data) });
        const result = await response.json();
        if (result.success) window.location.href = '/connexion';
        else alert(result.error);
    });
}

// Connexion
if (document.getElementById('connexionForm')) {
    document.getElementById('connexionForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const data = { email: document.getElementById('email').value, mot_de_passe: document.getElementById('password').value };
        const response = await fetch('/api/connexion', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(data) });
        const result = await response.json();
        if (result.success) window.location.href = '/';
        else alert(result.error);
    });
}

// Météo
async function loadMeteo() {
    const eleveur = JSON.parse(localStorage.getItem('eleveur') || '{}');
    if (!eleveur.region || !eleveur.type_elevage) return;
    try {
        const response = await fetch(`/api/meteo/${eleveur.region}/${eleveur.type_elevage}`);
        const meteo = await response.json();
        const content = `<div class="meteo-info ${meteo.alerte}"><div>🌡️ ${meteo.temperature}°C | 💧 ${meteo.humidite}% | ☔ ${meteo.pluie}mm</div><div>💧 ${meteo.conseil_eau}</div><div>🍽️ ${meteo.conseil_alimentation}</div></div>`;
        if (document.getElementById('meteoContent')) document.getElementById('meteoContent').innerHTML = content;
    } catch(e) {}
}

// Alertes épidémio
async function loadAlertesEpidemio() {
    const eleveur = JSON.parse(localStorage.getItem('eleveur') || '{}');
    if (!eleveur.region) return;
    const response = await fetch(`/api/alertes_epidemio/${eleveur.region}`);
    const alertes = await response.json();
    const container = document.getElementById('alertesContent');
    if (container) {
        if (alertes.length === 0) container.innerHTML = '<p>✅ Aucune alerte dans votre région</p>';
        else container.innerHTML = alertes.map(a => `<div class="alerte-item"><strong>🚨 ${a.maladie}</strong> - ${a.type}<br>📊 ${a.nb_signalements} signalements</div>`).join('');
    }
}

// Statistiques
async function loadStats() {
    const response = await fetch('/api/stats');
    const stats = await response.json();
    if (document.getElementById('totalObs')) document.getElementById('totalObs').innerText = stats.total_observations;
    if (document.getElementById('alertes7j')) document.getElementById('alertes7j').innerText = stats.alertes_7j;
    
    if (document.getElementById('typeChart')) {
        new Chart(document.getElementById('typeChart'), { type: 'bar', data: { labels: Object.keys(stats.stats_par_elevage), datasets: [{ label: 'Observations', data: Object.values(stats.stats_par_elevage), backgroundColor: '#1a5a2e' }] } });
    }
    if (document.getElementById('comportementChart')) {
        new Chart(document.getElementById('comportementChart'), { type: 'pie', data: { labels: Object.keys(stats.comportements), datasets: [{ data: Object.values(stats.comportements), backgroundColor: ['#28a745', '#ffc107', '#dc3545'] }] } });
    }
}

// Observations
async function loadObservations() {
    const response = await fetch('/api/observations');
    const observations = await response.json();
    const tbody = document.getElementById('observationsBody');
    if (tbody) {
        tbody.innerHTML = observations.map(obs => `<tr class="${obs.alerte ? 'alert-row' : ''}"><td>${new Date(obs.date).toLocaleDateString()}</td><td>${obs.animal_id}</td><td>${obs.type_elevage}</td><td>${obs.temperature}°C</td><td>${obs.alerte ? '⚠️' : '✓'}</td></tr>`).join('');
    }
}

// Envoi observation
if (document.getElementById('observationForm')) {
    document.getElementById('observationForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const symptomes = Array.from(document.querySelectorAll('.checkbox-group input:checked')).map(cb => cb.value);
        const data = {
            animal_id: document.getElementById('animal_id').value,
            type_elevage: document.getElementById('type_elevage').value,
            temperature: parseFloat(document.getElementById('temperature').value),
            comportement: document.getElementById('comportement').value,
            alimentation: document.getElementById('alimentation').value,
            symptomes: symptomes,
            traitement: document.getElementById('traitement').value,
            maladie_suspectee: document.getElementById('maladie_suspectee').value
        };
        const response = await fetch('/api/observation', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(data) });
        const result = await response.json();
        const msgDiv = document.getElementById('message');
        if (result.success) {
            msgDiv.className = 'message success';
            msgDiv.innerText = result.alerte ? '⚠️ Alerte détectée !' : '✓ Enregistré';
            msgDiv.style.display = 'block';
            setTimeout(() => msgDiv.style.display = 'none', 3000);
        }
    });
}

checkSession();