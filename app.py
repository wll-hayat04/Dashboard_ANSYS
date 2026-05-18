from io import BytesIO

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st


# ============================================================
# Configuration générale
# ============================================================

st.set_page_config(
    page_title="Dashboard ANSYS — Plaque trouée",
    page_icon="⚙️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# Style CSS
# ============================================================

st.markdown(
    """
    <style>
        .main { background: #f6f7fb; }

        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 2rem;
        }

        .hero {
            background: linear-gradient(135deg, #4b22b7 0%, #6f3de8 55%, #9f7aea 100%);
            padding: 2.2rem 2rem;
            border-radius: 28px;
            color: white;
            box-shadow: 0 18px 40px rgba(75, 34, 183, 0.20);
            margin-bottom: 1.5rem;
        }

        .hero h1 {
            font-size: 2.7rem;
            margin-bottom: 0.4rem;
            font-weight: 800;
        }

        .hero p {
            font-size: 1.05rem;
            opacity: 0.95;
            margin-bottom: 0;
        }

        .section-title {
            font-size: 1.45rem;
            font-weight: 800;
            color: #22223b;
            margin-top: 1.2rem;
            margin-bottom: 0.8rem;
        }

        .card {
            background: white;
            padding: 1.2rem 1.25rem;
            border-radius: 22px;
            border: 1px solid #ece7ff;
            box-shadow: 0 8px 28px rgba(40, 30, 80, 0.06);
            min-height: 130px;
        }

        .metric-card {
            background: white;
            padding: 1.15rem 1.25rem;
            border-radius: 22px;
            border: 1px solid #e7e2ff;
            box-shadow: 0 10px 30px rgba(80, 50, 160, 0.08);
        }

        .metric-label {
            color: #6b6477;
            font-size: 0.9rem;
            font-weight: 600;
        }

        .metric-value {
            color: #4b22b7;
            font-size: 2rem;
            font-weight: 900;
            margin-top: 0.25rem;
        }

        .metric-sub {
            color: #777;
            font-size: 0.82rem;
        }

        .warning-box {
            background: #fff6dd;
            border: 1px solid #f6d98b;
            color: #27233a;
            border-radius: 18px;
            padding: 1rem 1.2rem;
            margin: 0.8rem 0 1.2rem 0;
        }

        .success-box {
            background: #f0eaff;
            border: 1px solid #d8c9ff;
            color: #251652;
            border-radius: 18px;
            padding: 1rem 1.2rem;
            margin-top: 0.8rem;
        }

        .small-muted {
            color: #7b7686;
            font-size: 0.88rem;
        }

        div[data-testid="stMetricValue"] {
            color: #4b22b7;
            font-weight: 800;
        }

        div[data-testid="stSidebar"] {
            background: #ffffff;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# Données par défaut
# ============================================================

DEFAULT_DATA = pd.DataFrame(
    {
        "diametre_mm": [10, 20],
        "sigma_vm_mpa": [398.00, 407.94],
        "sigma_x_max_mpa": [105.37, 128.53],
        "sigma_x_min_mpa": [-181.34, -186.06],
        "zone_critique": ["Bord du trou", "Bord du trou"],
    }
)


# ============================================================
# Fonctions utilitaires
# ============================================================

@st.cache_data
def load_default_data() -> pd.DataFrame:
    """
    Charge resultats_ansys.csv si le fichier existe.
    Sinon, utilise les valeurs par défaut.
    """
    try:
        return pd.read_csv("resultats_ansys.csv")
    except FileNotFoundError:
        return DEFAULT_DATA.copy()


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Nettoie les noms de colonnes ANSYS/CSV."""
    out = df.copy()
    out.columns = (
        out.columns.astype(str)
        .str.strip()
        .str.replace("\ufeff", "", regex=False)
        .str.replace('"', "", regex=False)
    )
    return out


def read_ansys_file(uploaded_file) -> pd.DataFrame:
    """
    Lit plusieurs formats possibles :
    - CSV propre avec virgules
    - CSV/TXT ANSYS séparé par tabulation
    - CSV/TXT ANSYS séparé par point-virgule
    """
    uploaded_file.seek(0)

    try:
        df = pd.read_csv(uploaded_file, sep=None, engine="python")
    except Exception:
        uploaded_file.seek(0)
        df = pd.read_csv(uploaded_file, sep="\t", engine="python")

    return normalize_columns(df)


def is_prepared_dashboard_file(df: pd.DataFrame) -> bool:
    required = {"diametre_mm", "sigma_vm_mpa", "sigma_x_max_mpa", "sigma_x_min_mpa"}
    return required.issubset(set(df.columns))


def is_raw_ansys_file(df: pd.DataFrame) -> bool:
    return ("Maximum [Pa]" in df.columns) and ("Minimum [Pa]" in df.columns)


def convert_raw_ansys_to_dashboard_format(
    raw_df: pd.DataFrame,
    diametre: float,
    type_resultat: str,
) -> pd.DataFrame:
    """Convertit un export brut ANSYS en MPa."""
    max_mpa = float(raw_df["Maximum [Pa]"].iloc[-1]) / 1e6
    min_mpa = float(raw_df["Minimum [Pa]"].iloc[-1]) / 1e6

    if type_resultat == "Von Mises":
        return pd.DataFrame(
            {
                "diametre_mm": [diametre],
                "sigma_vm_mpa": [max_mpa],
                "sigma_x_max_mpa": [0.0],
                "sigma_x_min_mpa": [0.0],
                "zone_critique": ["Bord du trou"],
            }
        )

    return pd.DataFrame(
        {
            "diametre_mm": [diametre],
            "sigma_vm_mpa": [0.0],
            "sigma_x_max_mpa": [max_mpa],
            "sigma_x_min_mpa": [min_mpa],
            "zone_critique": ["Bord du trou"],
        }
    )


def compute_indicators(df: pd.DataFrame, sigma_nom: float, largeur: float) -> pd.DataFrame:
    """Ajoute les indicateurs de post-traitement."""
    out = df.copy()

    numeric_cols = ["diametre_mm", "sigma_vm_mpa", "sigma_x_max_mpa", "sigma_x_min_mpa"]
    for col in numeric_cols:
        out[col] = pd.to_numeric(out[col], errors="coerce").fillna(0.0)

    out["d/W"] = out["diametre_mm"] / largeur
    out["Kt_FEM_VM"] = out["sigma_vm_mpa"] / sigma_nom

    # Correction de plaque finie type Howland/Roark
    x = out["d/W"]
    out["Kt_theorique"] = 3 - 3.13 * x + 3.66 * x**2 - 1.53 * x**3
    out["sigma_theorique_mpa"] = out["Kt_theorique"] * sigma_nom

    out["erreur_absolue_mpa"] = (out["sigma_vm_mpa"] - out["sigma_theorique_mpa"]).abs()
    out["erreur_relative_pct"] = (out["erreur_absolue_mpa"] / out["sigma_theorique_mpa"]) * 100

    return out


def make_plot(df: pd.DataFrame, y_col: str, title: str, ylabel: str):
    """
    Crée un graphe compact.
    Taille réduite : figsize=(5.5, 3.2)
    """
    fig, ax = plt.subplots(figsize=(5.5, 3.2))
    ax.plot(df["diametre_mm"], df[y_col], marker="o", linewidth=2.2)
    ax.set_xlabel("Diamètre du trou (mm)", fontsize=9)
    ax.set_ylabel(ylabel, fontsize=9)
    ax.set_title(title, fontsize=11)
    ax.grid(True, alpha=0.35)
    ax.tick_params(axis="both", labelsize=8)
    fig.tight_layout()
    return fig


def make_comparison_plot(df: pd.DataFrame):
    """Crée un graphe compact ANSYS / Théorie."""
    fig, ax = plt.subplots(figsize=(5.5, 3.2))
    ax.plot(
        df["diametre_mm"],
        df["sigma_vm_mpa"],
        marker="o",
        linewidth=2.2,
        label="ANSYS — Von Mises",
    )
    ax.plot(
        df["diametre_mm"],
        df["sigma_theorique_mpa"],
        marker="s",
        linewidth=2.2,
        label="Théorie",
    )
    ax.set_xlabel("Diamètre du trou (mm)", fontsize=9)
    ax.set_ylabel("Contrainte maximale (MPa)", fontsize=9)
    ax.set_title("Comparaison ANSYS / Théorie", fontsize=11)
    ax.legend(fontsize=8)
    ax.grid(True, alpha=0.35)
    ax.tick_params(axis="both", labelsize=8)
    fig.tight_layout()
    return fig


def fig_to_png_bytes(fig) -> bytes:
    buffer = BytesIO()
    fig.savefig(buffer, format="png", dpi=220, bbox_inches="tight")
    buffer.seek(0)
    return buffer.getvalue()


# ============================================================
# Sidebar
# ============================================================

st.sidebar.title("⚙️ Paramètres")
st.sidebar.markdown("Réglez les hypothèses communes utilisées dans le post-traitement.")

sigma_nom = st.sidebar.number_input(
    "Contrainte nominale σ₀ (MPa)",
    min_value=1.0,
    value=100.0,
    step=10.0,
)

largeur = st.sidebar.number_input(
    "Largeur de la plaque W (mm)",
    min_value=1.0,
    value=100.0,
    step=10.0,
)

st.sidebar.divider()

uploaded = st.sidebar.file_uploader(
    "Importer un fichier ANSYS",
    type=["csv", "txt"],
    help="Accepte soit un CSV préparé, soit un export brut ANSYS.",
)

diametre_importe = st.sidebar.number_input(
    "Diamètre associé au fichier importé (mm)",
    min_value=1.0,
    value=10.0,
    step=1.0,
)

type_resultat_importe = st.sidebar.selectbox(
    "Type de résultat importé",
    ["Von Mises", "Normal X"],
)


# ============================================================
# Chargement des données
# ============================================================

if uploaded is not None:
    raw_df = read_ansys_file(uploaded)

    st.subheader("📄 Fichier importé")
    st.dataframe(raw_df, use_container_width=True)

    if is_prepared_dashboard_file(raw_df):
        df_raw = raw_df

    elif is_raw_ansys_file(raw_df):
        st.warning("Fichier ANSYS brut détecté. Conversion automatique en MPa.")

        max_mpa = float(raw_df["Maximum [Pa]"].iloc[-1]) / 1e6
        min_mpa = float(raw_df["Minimum [Pa]"].iloc[-1]) / 1e6

        st.success(f"Maximum détecté : {max_mpa:.2f} MPa")
        st.success(f"Minimum détecté : {min_mpa:.2f} MPa")

        df_raw = convert_raw_ansys_to_dashboard_format(
            raw_df=raw_df,
            diametre=diametre_importe,
            type_resultat=type_resultat_importe,
        )

    else:
        st.error(
            "Format non reconnu. Le fichier doit contenir soit les colonnes "
            "`diametre_mm, sigma_vm_mpa, sigma_x_max_mpa, sigma_x_min_mpa`, "
            "soit les colonnes ANSYS `Minimum [Pa]` et `Maximum [Pa]`."
        )
        st.stop()

else:
    df_raw = load_default_data()

required_cols = {"diametre_mm", "sigma_vm_mpa", "sigma_x_max_mpa", "sigma_x_min_mpa"}
missing = required_cols.difference(df_raw.columns)

if missing:
    st.error(f"Colonnes manquantes dans le fichier : {', '.join(missing)}")
    st.stop()

df = compute_indicators(df_raw, sigma_nom, largeur)


# ============================================================
# Header
# ============================================================

st.markdown(
    """
    <div class="hero">
        <h1>Dashboard ANSYS — Plaque trouée</h1>
        <p>
            Post-traitement des résultats ANSYS pour analyser l’influence du diamètre du trou
            sur la concentration des contraintes dans une plaque soumise à une traction uniaxiale.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="warning-box">
        <b>Hypothèse de comparaison :</b> même matériau, même épaisseur, même chargement,
        mêmes conditions aux limites et même type de maillage. Seul le diamètre du trou varie.
    </div>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# Métriques principales
# ============================================================

st.markdown('<div class="section-title">Résumé numérique</div>', unsafe_allow_html=True)

df_sorted = df.sort_values("diametre_mm")
d_min = df_sorted.iloc[0]
d_max = df_sorted.iloc[-1]

if len(df_sorted) > 1 and d_min["sigma_vm_mpa"] != 0 and d_min["sigma_x_max_mpa"] != 0:
    augmentation_vm = ((d_max["sigma_vm_mpa"] - d_min["sigma_vm_mpa"]) / d_min["sigma_vm_mpa"]) * 100
    augmentation_x = ((d_max["sigma_x_max_mpa"] - d_min["sigma_x_max_mpa"]) / d_min["sigma_x_max_mpa"]) * 100
else:
    augmentation_vm = 0.0
    augmentation_x = 0.0

c1, c2, c3, c4 = st.columns(4)

with c1:
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">Von Mises max — d = {d_min['diametre_mm']:.0f} mm</div>
            <div class="metric-value">{d_min['sigma_vm_mpa']:.2f} MPa</div>
            <div class="metric-sub">Résultat ANSYS</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with c2:
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">σX max — d = {d_min['diametre_mm']:.0f} mm</div>
            <div class="metric-value">{d_min['sigma_x_max_mpa']:.2f} MPa</div>
            <div class="metric-sub">Contrainte normale X</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with c3:
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">Augmentation Von Mises</div>
            <div class="metric-value">{augmentation_vm:.2f} %</div>
            <div class="metric-sub">si plusieurs diamètres sont chargés</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with c4:
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">Augmentation σX max</div>
            <div class="metric-value">{augmentation_x:.2f} %</div>
            <div class="metric-sub">si plusieurs diamètres sont chargés</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ============================================================
# Tableau
# ============================================================

st.markdown('<div class="section-title">Tableau comparatif complet</div>', unsafe_allow_html=True)

display_cols = [
    "diametre_mm",
    "sigma_vm_mpa",
    "sigma_x_max_mpa",
    "sigma_x_min_mpa",
    "d/W",
    "Kt_FEM_VM",
    "Kt_theorique",
    "sigma_theorique_mpa",
    "erreur_absolue_mpa",
    "erreur_relative_pct",
]

df_display = df[display_cols].rename(
    columns={
        "diametre_mm": "Diamètre (mm)",
        "sigma_vm_mpa": "σVM,max ANSYS (MPa)",
        "sigma_x_max_mpa": "σX,max ANSYS (MPa)",
        "sigma_x_min_mpa": "σX,min ANSYS (MPa)",
        "Kt_FEM_VM": "Kt FEM",
        "Kt_theorique": "Kt théorique",
        "sigma_theorique_mpa": "σ théorique (MPa)",
        "erreur_absolue_mpa": "Erreur absolue (MPa)",
        "erreur_relative_pct": "Erreur relative (%)",
    }
)

st.dataframe(
    df_display.style.format(
        {
            "Diamètre (mm)": "{:.0f}",
            "σVM,max ANSYS (MPa)": "{:.2f}",
            "σX,max ANSYS (MPa)": "{:.2f}",
            "σX,min ANSYS (MPa)": "{:.2f}",
            "d/W": "{:.3f}",
            "Kt FEM": "{:.3f}",
            "Kt théorique": "{:.3f}",
            "σ théorique (MPa)": "{:.2f}",
            "Erreur absolue (MPa)": "{:.2f}",
            "Erreur relative (%)": "{:.2f}",
        }
    ),
    use_container_width=True,
)


# ============================================================
# Graphiques
# ============================================================

st.markdown('<div class="section-title">Visualisation des résultats</div>', unsafe_allow_html=True)

tab1, tab2, tab3 = st.tabs(["Von Mises", "Normal Stress X", "ANSYS / Théorie"])

with tab1:
    fig1 = make_plot(
        df,
        "sigma_vm_mpa",
        "Influence du diamètre sur la contrainte de Von Mises",
        "σVM,max (MPa)",
    )
    st.pyplot(fig1, use_container_width=False)
    st.download_button(
        "Télécharger le graphe Von Mises",
        data=fig_to_png_bytes(fig1),
        file_name="graphe_von_mises.png",
        mime="image/png",
    )

with tab2:
    fig2 = make_plot(
        df,
        "sigma_x_max_mpa",
        "Influence du diamètre sur la contrainte normale X",
        "σX,max (MPa)",
    )
    st.pyplot(fig2, use_container_width=False)
    st.download_button(
        "Télécharger le graphe Normal X",
        data=fig_to_png_bytes(fig2),
        file_name="graphe_normal_x.png",
        mime="image/png",
    )

with tab3:
    fig3 = make_comparison_plot(df)
    st.pyplot(fig3, use_container_width=False)
    st.download_button(
        "Télécharger le graphe ANSYS / Théorie",
        data=fig_to_png_bytes(fig3),
        file_name="comparaison_ansys_theorie.png",
        mime="image/png",
    )


# ============================================================
# Interprétation
# ============================================================

st.markdown('<div class="section-title">Interprétation automatique</div>', unsafe_allow_html=True)

left, right = st.columns([1.3, 1])

with left:
    st.markdown(
        f"""
        <div class="card">
            <h3 style="color:#4b22b7; margin-top:0;">Lecture mécanique</h3>
            <p>
                Le premier diamètre analysé est <b>{d_min['diametre_mm']:.0f} mm</b>.
                La contrainte de Von Mises maximale vaut
                <b>{d_min['sigma_vm_mpa']:.2f} MPa</b> et la contrainte normale maximale selon X vaut
                <b>{d_min['sigma_x_max_mpa']:.2f} MPa</b>.
            </p>
            <p>
                La zone critique reste localisée au voisinage du trou.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

with right:
    st.markdown(
        """
        <div class="card" style="text-align:center;">
            <h3 style="color:#4b22b7;">Relation observée</h3>
            <div style="font-size:2.5rem; font-weight:900; color:#4b22b7;">
                d ↑ ⇒ σ<sub>max</sub> ↑
            </div>
            <p class="small-muted">
                Plus le trou est grand, plus la contrainte maximale augmente.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown(
    """
    <div class="success-box">
        <b>Message clé :</b> le diamètre du trou est un paramètre critique de conception.
        Il influence directement la concentration des contraintes et donc le risque de rupture.
    </div>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# Export
# ============================================================

st.markdown('<div class="section-title">Export des résultats</div>', unsafe_allow_html=True)

csv = df_display.to_csv(index=False).encode("utf-8")

st.download_button(
    label="⬇️ Télécharger le tableau traité en CSV",
    data=csv,
    file_name="resultats_dashboard_ansys.csv",
    mime="text/csv",
)

st.caption("Dashboard réalisé pour le post-traitement des résultats ANSYS — plaque trouée.")
