from flask import Flask, request, jsonify, render_template, Response
from pathlib import Path
import sqlite3
import csv
import io
import os

app = Flask(__name__)
DATABASE = Path(__file__).resolve().parent / "diplomaatique_database.db"


def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

# Page principale 
@app.route('/')
def index():
    return render_template('index.html')


# Recherche
@app.route('/api/search', methods=['GET'])
def search_arretes():
    mot_cle           = request.args.get('q', '').strip()
    page              = int(request.args.get('page', 1))
    per_page          = int(request.args.get('per_page', 20))
    prefecture_filter = request.args.get('prefecture', '').strip()
    date_debut        = request.args.get('date_debut', '').strip()
    date_fin          = request.args.get('date_fin', '').strip()

    if not mot_cle:
        return jsonify({'results': [], 'total': 0, 'page': page, 'pages': 0})

    conn   = get_db_connection()
    cursor = conn.cursor()
    param  = f"%{mot_cle}%"
    offset = (page - 1) * per_page

    conditions   = "WHERE (titre LIKE ? OR texte_complet LIKE ?)"
    params_count = [param, param]
    params_data  = [param, param]

    if prefecture_filter:
        conditions += " AND prefecture = ?"
        params_count.append(prefecture_filter)
        params_data.append(prefecture_filter)

    if date_debut:
        conditions += " AND date >= ?"
        params_count.append(date_debut)
        params_data.append(date_debut)

    if date_fin:
        conditions += " AND date <= ?"
        params_count.append(date_fin)
        params_data.append(date_fin)

    cursor.execute(f"SELECT COUNT(*) FROM Arretes {conditions}", params_count)
    total = cursor.fetchone()[0]

    params_data.extend([per_page, offset])
    cursor.execute(f"""
        SELECT id_raa, prefecture, date, titre, cheminPDF
        FROM Arretes
        {conditions}
        ORDER BY date DESC
        LIMIT ? OFFSET ?
    """, params_data)
    rows = cursor.fetchall()

    cursor.execute(
        "SELECT DISTINCT prefecture FROM Arretes WHERE prefecture IS NOT NULL AND prefecture != '' ORDER BY prefecture"
    )
    prefectures = [r[0] for r in cursor.fetchall()]
    conn.close()

    resultats = []
    for row in rows:
        chemin = row["cheminPDF"] or ""
        resultats.append({
            "id":         row["id_raa"],
            "prefecture": row["prefecture"] or "Non renseignée",
            "date":       row["date"]       or "Date inconnue",
            "titre":      row["titre"]      or "Sans titre",
            "cheminPDF":  chemin,
        })

    return jsonify({
        'results':     resultats,
        'total':       total,
        'page':        page,
        'pages':       (total + per_page - 1) // per_page,
        'prefectures': prefectures,
    })


# Detail d'un arrêté 
@app.route('/api/arrete/<path:id_raa>', methods=['GET'])
def get_arrete(id_raa):
    conn   = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM Arretes WHERE id_raa = ?", (id_raa,))
    row = cursor.fetchone()
    conn.close()

    if not row:
        return jsonify({'error': 'Arrêté introuvable'}), 404

    return jsonify({
        "id":            row["id_raa"],
        "prefecture":    row["prefecture"]    or "Non renseignée",
        "date":          row["date"]          or "Date inconnue",
        "titre":         row["titre"]         or "Sans titre",
        "cheminPDF":     row["cheminPDF"]     or "",
        "texte_complet": row["texte_complet"] or "",
    })


# Export CSV 
@app.route('/api/export', methods=['GET'])
def export_csv():
    mot_cle           = request.args.get('q', '').strip()
    prefecture_filter = request.args.get('prefecture', '').strip()
    date_debut        = request.args.get('date_debut', '').strip()
    date_fin          = request.args.get('date_fin', '').strip()

    conn   = get_db_connection()
    cursor = conn.cursor()

    conditions = "WHERE 1=1"
    params     = []

    if mot_cle:
        conditions += " AND (titre LIKE ? OR texte_complet LIKE ?)"
        p = f"%{mot_cle}%"
        params.extend([p, p])

    if prefecture_filter:
        conditions += " AND prefecture = ?"
        params.append(prefecture_filter)

    if date_debut:
        conditions += " AND date >= ?"
        params.append(date_debut)

    if date_fin:
        conditions += " AND date <= ?"
        params.append(date_fin)

    cursor.execute(f"""
        SELECT id_raa, prefecture, date, titre, cheminPDF
        FROM Arretes {conditions}
        ORDER BY date DESC
    """, params)
    rows = cursor.fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output, delimiter=';', quoting=csv.QUOTE_ALL)
    writer.writerow(["ID RAA", "Préfecture", "Date", "Titre", "Lien PDF"])
    for row in rows:
        writer.writerow([
            row["id_raa"]     or "",
            row["prefecture"] or "",
            row["date"]       or "",
            row["titre"]      or "",
            row["cheminPDF"]  or "",
        ])

    response = Response(
        "\ufeff" + output.getvalue(),  # BOM UTF-8 pour Excel
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=arretes.csv"}
    )
    return response


# Statistiques globales
@app.route('/api/stats', methods=['GET'])
def get_stats():
    conn   = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM Arretes")
    total = cursor.fetchone()[0]

    cursor.execute(
        "SELECT COUNT(DISTINCT prefecture) FROM Arretes WHERE prefecture IS NOT NULL AND prefecture != ''"
    )
    nb_prefectures = cursor.fetchone()[0]

    cursor.execute("SELECT MIN(date) FROM Arretes WHERE date IS NOT NULL AND date != ''")
    row = cursor.fetchone()
    date_min_raw = row[0] if row else None
    annee_min = date_min_raw[:4] if date_min_raw and len(date_min_raw) >= 4 else None

    cursor.execute(
        "SELECT DISTINCT prefecture FROM Arretes WHERE prefecture IS NOT NULL AND prefecture != '' ORDER BY prefecture"
    )
    prefectures = [r[0] for r in cursor.fetchall()]

    conn.close()

    return jsonify({
        'total_arretes':  total,
        'nb_prefectures': nb_prefectures,
        'annee_min':      annee_min,
        'prefectures':    prefectures,
    })


# Statistiques par préfecture
@app.route('/api/stats/prefectures', methods=['GET'])
def stats_prefectures():
    conn   = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT prefecture, COUNT(*) as nb
        FROM Arretes
        WHERE prefecture IS NOT NULL AND prefecture != ''
        GROUP BY prefecture
        ORDER BY nb DESC
    """)
    rows = cursor.fetchall()
    conn.close()

    return jsonify([{"prefecture": r["prefecture"], "nb": r["nb"]} for r in rows])


if __name__ == '__main__':
    app.run(debug=True)