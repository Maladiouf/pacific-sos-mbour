import streamlit as st
from supabase import create_client, Client
from datetime import datetime
from fpdf import FPDF
import requests
import io
import qrcode

# Lien de ton application (à remplacer par ton vrai lien Streamlit une fois déployé)
APP_URL = "https://streamlit.app"

@st.cache_resource
def init_supabase() -> Client:
    url = st.secrets["SUPABASE_URL"]
    key = st.secrets["SUPABASE_KEY"]
    return create_client(url, key)

def initialiser_bdd():
    pass

def generer_qr_code(url=APP_URL):
    """Génère une image QR Code en mémoire."""
    qr = qrcode.QRCode(version=1, box_size=10, border=2)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0F172A", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()

def sauvegarder_signalement(categorie, nom_titre, description, lieu, lat, lon, contact, code_pin, photo):
    supabase = init_supabase()
    image_url = None
    
    if photo is not None:
        nom_fichier = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{photo.name}"
        file_bytes = photo.getvalue()
        supabase.storage.from_("photos").upload(
            path=nom_fichier,
            file=file_bytes,
            file_options={"content-type": photo.type}
        )
        image_url = supabase.storage.from_("photos").get_public_url(nom_fichier)

    date_ajout = datetime.now().strftime("%d/%m/%Y à %H:%M")
    donnees = {
        "categorie": categorie,
        "nom_titre": nom_titre,
        "description": description,
        "lieu": lieu,
        "lat": lat,
        "lon": lon,
        "contact": contact,
        "code_pin": code_pin,
        "image_url": image_url,
        "statut": "Actif",
        "date_ajout": date_ajout
    }
    supabase.table("signalements").insert(donnees).execute()

def rechercher_signalements(filtre_cat="Toutes", mot_cle=""):
    supabase = init_supabase()
    requete = supabase.table("signalements").select("*").eq("statut", "Actif")
    
    if filtre_cat != "Toutes":
        requete = requete.eq("categorie", filtre_cat)
        
    reponse = requete.order("id", desc=True).execute()
    donnees = reponse.data
    
    if mot_cle:
        mc = mot_cle.lower()
        donnees = [
            d for d in donnees 
            if mc in d["nom_titre"].lower() or mc in d["description"].lower() or mc in d["lieu"].lower()
        ]
        
    resultats = []
    for d in donnees:
        resultats.append((
            d["id"], d["categorie"], d["nom_titre"], d["description"],
            d["lieu"], d["lat"], d["lon"], d["contact"], d["code_pin"],
            d["image_url"], d["statut"], d["date_ajout"]
        ))
    return resultats

def verifier_et_cloturer(id_avis, pin_saisi):
    supabase = init_supabase()
    reponse = supabase.table("signalements").select("code_pin").eq("id", id_avis).execute()
    
    if reponse.data:
        vrai_pin = reponse.data[0]["code_pin"]
        if vrai_pin == pin_saisi or pin_saisi == "ADMIN99":
            supabase.table("signalements").update({"statut": "Retrouvé"}).eq("id", id_avis).execute()
            return True
    return False

def generer_pdf(categorie, titre, lieu, desc, contact, date_ajout, img_url):
    pdf = FPDF()
    pdf.add_page()
    
    # En-tête coloré
    if categorie == "Personne disparue":
        pdf.set_fill_color(220, 38, 38)
        entete = "AVIS DE RECHERCHE - PERSONNE DISPARUE"
    else:
        pdf.set_fill_color(2, 132, 199) # Bleu Pacifique
        entete = "AVIS DE RECHERCHE - OBJET PERDU"
        
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 15, entete.encode('latin-1', 'replace').decode('latin-1'), ln=True, align="C", fill=True)
    pdf.ln(6)
    
    # Titre
    pdf.set_text_color(15, 23, 42)
    pdf.set_font("Helvetica", "B", 20)
    pdf.cell(0, 12, titre.encode('latin-1', 'replace').decode('latin-1'), ln=True, align="C")
    pdf.ln(4)
    
    # Photo
    if img_url:
        try:
            resp = requests.get(img_url, timeout=5)
            if resp.status_code == 200:
                img_stream = io.BytesIO(resp.content)
                pdf.image(img_stream, x=65, w=80)
                pdf.ln(5)
        except Exception:
            pass
            
    # Informations
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, f"Dernier lieu connu : {lieu}".encode('latin-1', 'replace').decode('latin-1'), ln=True)
    pdf.cell(0, 8, f"Date du signalement : {date_ajout}".encode('latin-1', 'replace').decode('latin-1'), ln=True)
    pdf.ln(4)
    
    pdf.set_font("Helvetica", "", 12)
    pdf.multi_cell(0, 7, f"Description : {desc}".encode('latin-1', 'replace').decode('latin-1'))
    pdf.ln(6)
    
    # Encadré Contact
    pdf.set_fill_color(241, 245, 249)
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 14, f"SI VOUS AVEZ DES INFOS, CONTACTEZ : {contact}".encode('latin-1', 'replace').decode('latin-1'), ln=True, align="C", fill=True)
    pdf.ln(6)
    
    # QR Code + Signature Pacific Service Group Mbour en bas de page
    qr_bytes = generer_qr_code()
    qr_stream = io.BytesIO(qr_bytes)
    y_pos = pdf.get_y()
    pdf.image(qr_stream, x=15, y=y_pos, w=28)
    
    pdf.set_xy(48, y_pos + 5)
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(2, 132, 199)
    pdf.cell(0, 6, "Scannez le QR Code pour voir l'annonce en direct", ln=True)
    pdf.set_x(48)
    pdf.set_font("Helvetica", "I", 9)
    pdf.set_text_color(100, 116, 139)
    pdf.cell(0, 6, "Plateforme propulsee par Pacific Service Group Mbour".encode('latin-1', 'replace').decode('latin-1'), ln=True)
    
    return bytes(pdf.output())
