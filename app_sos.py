import streamlit as st
import pandas as pd
import backend

# Configuration de la page
st.set_page_config(
    page_title="SOS Recherche | Pacific Service Group Mbour",
    page_icon="🌊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- DESIGN PERSONNALISÉ (CSS) ---
st.markdown("""
    <style>
    /* Bannière principale */
    .hero-banner {
        background: linear-gradient(135deg, #0369A1 0%, #0284C7 50%, #0EA5E9 100%);
        padding: 2rem;
        border-radius: 15px;
        color: white;
        margin-bottom: 1.5rem;
        box-shadow: 0 4px 15px rgba(2, 132, 199, 0.2);
    }
    .hero-title {
        font-size: 2.2rem;
        font-weight: 800;
        margin-bottom: 0.3rem;
    }
    .hero-subtitle {
        font-size: 1.1rem;
        opacity: 0.95;
    }
    /* Badges */
    .badge-personne {
        background-color: #FEE2E2;
        color: #DC2626;
        padding: 4px 12px;
        border-radius: 20px;
        font-weight: bold;
        font-size: 0.85rem;
        display: inline-block;
        margin-bottom: 8px;
    }
    .badge-objet {
        background-color: #E0F2FE;
        color: #0284C7;
        padding: 4px 12px;
        border-radius: 20px;
        font-weight: bold;
        font-size: 0.85rem;
        display: inline-block;
        margin-bottom: 8px;
    }
    /* Pied de page */
    .footer {
        text-align: center;
        padding: 1.5rem;
        margin-top: 3rem;
        border-top: 1px solid #E2E8F0;
        color: #64748B;
        font-size: 0.9rem;
    }
    </style>
""", unsafe_allow_html=True)

backend.initialiser_bdd()

# --- BARRE LATÉRALE (MENU + QR CODE + CRÉATEUR) ---
with st.sidebar:
    st.markdown("### 🌊 Pacific Service Group")
    st.caption("Innovation & Services Numériques - Mbour")
    st.divider()
    
    menu = st.radio("Navigation", ["📋 Avis & Carte Interactive", "➕ Publier un signalement"])
    
    st.divider()
    st.markdown("#### 📱 Accès Mobile Rapide")
    st.write("Scannez ce QR Code pour ouvrir l'application sur votre téléphone :")
    
    # Permet de personnaliser le lien si besoin ou utilise celui par défaut
    lien_app = st.text_input("Lien de l'application :", value=backend.APP_URL, label_visibility="collapsed")
    qr_bytes = backend.generer_qr_code(lien_app)
    st.image(qr_bytes, width=180)
    st.download_button(
        label="⬇️ Télécharger le QR Code",
        data=qr_bytes,
        file_name="QRCode_SOS_PacificServiceGroup.png",
        mime="image/png",
        use_container_width=True
    )

# --- EN-TÊTE PRINCIPAL ---
st.markdown("""
    <div class="hero-banner">
        <div class="hero-title">🚨 Plateforme d'Avis de Recherche</div>
        <div class="hero-subtitle">Retrouvons ensemble les objets perdus et les personnes disparues à Mbour et partout au Sénégal.</div>
    </div>
""", unsafe_allow_html=True)

st.info("⚠️ **Numéros d'urgence Sénégal :** Police Secours (**17**) | Gendarmerie (**800 00 20 20**) | Sapeurs-Pompiers (**18**)")

# --- PAGE 1 : CONSULTER, CARTE & PDF ---
if menu == "📋 Avis & Carte Interactive":
    col1, col2 = st.columns([3, 1])
    with col1:
        mot_cle = st.text_input("🔍 Rechercher un avis", placeholder="Tapez un nom, un quartier (Saly, Tefess, Oncad...), un objet...")
    with col2:
        filtre_cat = st.selectbox("📂 Filtrer par catégorie", ["Toutes", "Objet perdu", "Personne disparue"])

    resultats = backend.rechercher_signalements(filtre_cat, mot_cle)

    # Carte interactive
    points_carte = [{"lat": r[5], "lon": r[6], "titre": r[2]} for r in resultats if r[5] and r[6]]
    if points_carte:
        with st.expander("🗺️ Afficher la carte des signalements actifs", expanded=False):
            df_map = pd.DataFrame(points_carte)
            st.map(df_map, latitude="lat", longitude="lon", size=25, color="#0284C7")

    st.markdown(f"#### 📌 **{len(resultats)}** signalement(s) en cours")

    for r in resultats:
        id_avis, cat, titre, desc, lieu, lat, lon, contact, pin, img_path, statut, date_ajout = r
        
        with st.container(border=True):
            c_img, c_info, c_actions = st.columns([1.2, 2.5, 1.3])
            
            with c_img:
                if img_path:
                    st.image(img_path, use_container_width=True)
                else:
                    st.markdown(
                        "<div style='background:#F1F5F9; height:160px; border-radius:10px; display:flex; align-items:center; justify-content:center; color:#94A3B8;'>📷 Aucune photo</div>",
                        unsafe_allow_html=True
                    )
                    
            with c_info:
                if cat == "Personne disparue":
                    st.markdown('<span class="badge-personne">🚨 PERSONNE DISPARUE</span>', unsafe_allow_html=True)
                else:
                    st.markdown('<span class="badge-objet">🎒 OBJET PERDU</span>', unsafe_allow_html=True)
                    
                st.markdown(f"### {titre}")
                st.write(f"**📍 Dernier lieu connu :** {lieu}")
                st.write(f"**📝 Description :** {desc}")
                st.write(f"**📞 Contact direct :** `{contact}`")
                st.caption(f"🕒 Publié le {date_ajout} • Réf #{id_avis}")
                
            with c_actions:
                st.write("**Actions :**")
                pdf_bytes = backend.generer_pdf(cat, titre, lieu, desc, contact, date_ajout, img_path)
                st.download_button(
                    label="📄 Affiche PDF + QR",
                    data=pdf_bytes,
                    file_name=f"Avis_SOS_{id_avis}.pdf",
                    mime="application/pdf",
                    key=f"pdf_{id_avis}",
                    use_container_width=True
                )
                
                with st.popover("✅ Marquer retrouvé", use_container_width=True):
                    st.write("Clôturer cette annonce :")
                    pin_entre = st.text_input("Code PIN de l'annonce :", type="password", key=f"pin_{id_avis}")
                    if st.button("Valider la clôture", key=f"val_{id_avis}", type="primary"):
                        if backend.verifier_et_cloturer(id_avis, pin_entre):
                            st.success("Signalement clôturé !")
                            st.rerun()
                        else:
                            st.error("Code PIN incorrect.")

# --- PAGE 2 : PUBLIER UN SIGNALEMENT ---
elif menu == "➕ Publier un signalement":
    st.subheader("📝 Créer un nouvel avis de recherche")
    st.write("Remplissez les informations ci-dessous. Une affiche PDF avec QR Code sera automatiquement générée.")
    
    with st.form("form_signalement", clear_on_submit=True):
        col_a, col_b = st.columns(2)
        with col_a:
            categorie = st.selectbox("Type de signalement *", ["Objet perdu", "Personne disparue"])
            nom_titre = st.text_input("Nom de l'objet ou de la personne *", placeholder="Ex: Téléphone Tecno Spark / Mamadou Diallo")
            lieu = st.text_input("Dernier lieu connu (Quartier, repère) *", placeholder="Ex: Marché central de Mbour, Saly Carrefour...")
            contact = st.text_input("Téléphone à contacter *", placeholder="Ex: 77 000 00 00")
            
        with col_b:
            code_pin = st.text_input("Créez un code PIN (4 chiffres) *", max_chars=6, type="password", help="Ce code vous permettra de retirer l'annonce une fois retrouvée.")
            photo = st.file_uploader("Ajouter une photo claire (JPG, PNG)", type=["jpg", "jpeg", "png"])
            st.markdown("**Coordonnées GPS (Par défaut : Mbour)**")
            c_lat, c_lon = st.columns(2)
            with c_lat:
                lat = st.number_input("Latitude", value=14.4167, format="%.4f")
            with c_lon:
                lon = st.number_input("Longitude", value=-16.9667, format="%.4f")

        description = st.text_area("Description détaillée *", placeholder="Indiquez la couleur, les vêtements portés, la marque, les signes particuliers...")
        
        if st.form_submit_button("🚀 Publier l'avis de recherche", type="primary", use_container_width=True):
            if not nom_titre or not lieu or not description or not contact or not code_pin:
                st.error("⚠️ Veuillez remplir tous les champs obligatoires marqués d'une étoile (*).")
            else:
                backend.sauvegarder_signalement(categorie, nom_titre, description, lieu, lat, lon, contact, code_pin, photo)
                st.success("✅ Votre avis a été publié avec succès ! Conservez bien votre code PIN.")

# --- PIED DE PAGE OFFICIEL ---
st.markdown("""
    <div class="footer">
        Conçu et développé par <strong>Pacific Service Group Mbour</strong> 🌊<br>
        Service communautaire d'entraide et de recherche • Tous droits réservés © 2026
    </div>
""", unsafe_allow_html=True)
