"""
Pediatric Sepsis Phoenix-24 Calculator
Aplicación clínica para calcular el riesgo de Sepsis y Shock Séptico en niños
basado en los Phoenix Sepsis Criteria (2024)
"""

import streamlit as st
import pandas as pd
from typing import Dict, Optional

# Configuración de la página
st.set_page_config(
    page_title="Pediatric Sepsis Phoenix-24 Calculator",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS personalizado para alertas visuales
st.markdown("""
<style>
    .big-score {
        font-size: 72px;
        font-weight: bold;
        text-align: center;
        padding: 20px;
    }
    .alert-green {
        background-color: #d4edda;
        border: 2px solid #28a745;
        border-radius: 10px;
        padding: 20px;
        text-align: center;
        font-size: 24px;
        color: #155724;
        font-weight: bold;
    }
    .alert-orange {
        background-color: #fff3cd;
        border: 2px solid #ffc107;
        border-radius: 10px;
        padding: 20px;
        text-align: center;
        font-size: 24px;
        color: #856404;
        font-weight: bold;
    }
    .alert-red {
        background-color: #f8d7da;
        border: 3px solid #dc3545;
        border-radius: 10px;
        padding: 20px;
        text-align: center;
        font-size: 28px;
        color: #721c24;
        font-weight: bold;
        animation: pulse 2s infinite;
    }
    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.7; }
    }
    .system-score {
        font-size: 18px;
        font-weight: bold;
        padding: 10px;
        margin: 5px 0;
    }
</style>
""", unsafe_allow_html=True)


def calculate_respiratory_score(
    pao2: Optional[float],
    spo2: Optional[float],
    fio2: Optional[float],
    mechanical_ventilation: bool
) -> int:
    """
    Calcula el score respiratorio Phoenix (0-3 puntos)
    """
    score = 0
    
    # Si está en ventilación mecánica, automáticamente tiene al menos 1 punto
    if mechanical_ventilation:
        score = 1
    
    # Cálculo de PaO2/FiO2 o SpO2/FiO2
    if pao2 is not None and fio2 is not None and fio2 > 0:
        pao2_fio2_ratio = pao2 / (fio2 / 100)
        if pao2_fio2_ratio < 200:
            score = max(score, 3)
        elif pao2_fio2_ratio < 300:
            score = max(score, 2)
        elif pao2_fio2_ratio < 400:
            score = max(score, 1)
    elif spo2 is not None and fio2 is not None and fio2 > 0:
        spo2_fio2_ratio = spo2 / (fio2 / 100)
        if spo2_fio2_ratio < 200:
            score = max(score, 3)
        elif spo2_fio2_ratio < 300:
            score = max(score, 2)
        elif spo2_fio2_ratio < 400:
            score = max(score, 1)
    
    # SpO2 absoluto
    if spo2 is not None:
        if spo2 < 88:
            score = max(score, 3)
        elif spo2 < 92:
            score = max(score, 2)
        elif spo2 < 95:
            score = max(score, 1)
    
    return min(score, 3)


def calculate_cardiovascular_score(
    map: Optional[float],
    lactate: Optional[float],
    vasopressors: list,
    age_years: int,
    age_months: int
) -> int:
    """
    Calcula el score cardiovascular Phoenix (0-3 puntos)
    """
    score = 0
    total_age_months = age_years * 12 + age_months
    
    # Uso de vasopresores
    if vasopressors:
        if any(v in vasopressors for v in ['Epinefrina', 'Norepinefrina', 'Dopamina']):
            score = max(score, 3)
        elif any(v in vasopressors for v in ['Dobutamina', 'Milrinona']):
            score = max(score, 2)
    
    # Presión Arterial Media (MAP) - valores normales según edad
    if map is not None:
        # Valores normales aproximados por edad
        if total_age_months < 1:  # Neonato
            normal_map = 40
        elif total_age_months < 12:  # Lactante
            normal_map = 50
        elif age_years < 5:  # Preescolar
            normal_map = 60
        else:  # Escolar/Adolescente
            normal_map = 70
        
        if map < normal_map * 0.5:
            score = max(score, 3)
        elif map < normal_map * 0.7:
            score = max(score, 2)
        elif map < normal_map * 0.85:
            score = max(score, 1)
    
    # Lactato
    if lactate is not None:
        if lactate >= 11:
            score = max(score, 3)
        elif lactate >= 5:
            score = max(score, 2)
        elif lactate >= 2:
            score = max(score, 1)
    
    return min(score, 3)


def calculate_coagulation_score(
    platelets: Optional[float],
    inr: Optional[float],
    d_dimer: Optional[float],
    fibrinogen: Optional[float]
) -> int:
    """
    Calcula el score de coagulación Phoenix (0-3 puntos)
    """
    score = 0
    
    # Plaquetas (x10³/μL)
    if platelets is not None:
        if platelets < 50:
            score = max(score, 3)
        elif platelets < 100:
            score = max(score, 2)
        elif platelets < 150:
            score = max(score, 1)
    
    # INR
    if inr is not None:
        if inr >= 2.0:
            score = max(score, 3)
        elif inr >= 1.5:
            score = max(score, 2)
        elif inr >= 1.3:
            score = max(score, 1)
    
    # Dímero D (mg/L)
    if d_dimer is not None:
        if d_dimer >= 5.0:
            score = max(score, 2)
        elif d_dimer >= 2.0:
            score = max(score, 1)
    
    # Fibrinógeno (mg/dL)
    if fibrinogen is not None:
        if fibrinogen < 100:
            score = max(score, 2)
        elif fibrinogen < 150:
            score = max(score, 1)
    
    return min(score, 3)


def calculate_neurological_score(
    gcs: Optional[int],
    pupillary_reactivity: Optional[str]
) -> int:
    """
    Calcula el score neurológico Phoenix (0-3 puntos)
    """
    score = 0
    
    # Escala de Glasgow (GCS)
    if gcs is not None:
        if gcs <= 8:
            score = max(score, 3)
        elif gcs <= 11:
            score = max(score, 2)
        elif gcs <= 13:
            score = max(score, 1)
    
    # Reactividad pupilar
    if pupillary_reactivity == "No reactiva":
        score = max(score, 3)
    elif pupillary_reactivity == "Disminuida":
        score = max(score, 1)
    
    return min(score, 3)


def calculate_phoenix_score(patient_data: Dict) -> Dict:
    """
    Calcula el Phoenix Sepsis Score total y los scores por sistema
    """
    respiratory_score = calculate_respiratory_score(
        patient_data.get('pao2'),
        patient_data.get('spo2'),
        patient_data.get('fio2'),
        patient_data.get('mechanical_ventilation', False)
    )
    
    cardiovascular_score = calculate_cardiovascular_score(
        patient_data.get('map'),
        patient_data.get('lactate'),
        patient_data.get('vasopressors', []),
        patient_data.get('age_years', 0),
        patient_data.get('age_months', 0)
    )
    
    coagulation_score = calculate_coagulation_score(
        patient_data.get('platelets'),
        patient_data.get('inr'),
        patient_data.get('d_dimer'),
        patient_data.get('fibrinogen')
    )
    
    neurological_score = calculate_neurological_score(
        patient_data.get('gcs'),
        patient_data.get('pupillary_reactivity')
    )
    
    total_score = respiratory_score + cardiovascular_score + coagulation_score + neurological_score
    
    # Diagnóstico
    has_sepsis = total_score >= 2  # Asumiendo sospecha de infección
    has_septic_shock = has_sepsis and cardiovascular_score >= 1
    
    if has_septic_shock:
        diagnosis = "SHOCK SÉPTICO"
        risk_level = "ALTO RIESGO"
    elif has_sepsis:
        diagnosis = "SEPSIS"
        risk_level = "RIESGO MODERADO"
    else:
        diagnosis = "BAJO RIESGO"
        risk_level = "BAJO RIESGO"
    
    return {
        'total_score': total_score,
        'respiratory_score': respiratory_score,
        'cardiovascular_score': cardiovascular_score,
        'coagulation_score': coagulation_score,
        'neurological_score': neurological_score,
        'diagnosis': diagnosis,
        'risk_level': risk_level,
        'has_sepsis': has_sepsis,
        'has_septic_shock': has_septic_shock
    }


# Título principal
st.title("🏥 Pediatric Sepsis Phoenix-24 Calculator")
st.markdown("### Calculadora de Riesgo de Sepsis y Shock Séptico - Criterios Phoenix (2024)")

# Formulario principal
with st.form("phoenix_sepsis_form"):
    st.markdown("---")
    st.subheader("📋 Datos del Paciente")
    
    # Datos Generales
    col1, col2 = st.columns(2)
    with col1:
        age_years = st.number_input("Edad (años)", min_value=0, max_value=17, value=0, step=1)
    with col2:
        age_months = st.number_input("Edad (meses)", min_value=0, max_value=11, value=0, step=1)
    
    st.markdown("---")
    st.subheader("🫁 Sistema Respiratorio")
    
    col1, col2 = st.columns(2)
    with col1:
        pao2 = st.number_input("PaO₂ (mmHg)", min_value=0.0, max_value=600.0, value=None, step=1.0, 
                               help="Presión parcial de oxígeno arterial")
        spo2 = st.number_input("SpO₂ (%)", min_value=0.0, max_value=100.0, value=None, step=1.0,
                               help="Saturación de oxígeno por pulsioximetría")
    with col2:
        fio2 = st.number_input("FiO₂ (%)", min_value=21.0, max_value=100.0, value=21.0, step=1.0,
                               help="Fracción inspirada de oxígeno")
        mechanical_ventilation = st.radio(
            "¿Está en Ventilación Mecánica?",
            ["No", "Sí"],
            horizontal=True
        )
    
    st.markdown("---")
    st.subheader("❤️ Sistema Cardiovascular")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        map = st.number_input("Presión Arterial Media - MAP (mmHg)", min_value=0.0, max_value=200.0, 
                             value=None, step=1.0)
    with col2:
        lactate = st.number_input("Lactato (mmol/L)", min_value=0.0, max_value=20.0, value=None, step=0.1)
    with col3:
        vasopressors = st.multiselect(
            "¿Usa vasopresores?",
            ["Dobutamina", "Dopamina", "Epinefrina", "Norepinefrina", "Milrinona"],
            default=[]
        )
    
    st.markdown("---")
    st.subheader("🩸 Sistema de Coagulación")
    
    col1, col2 = st.columns(2)
    with col1:
        platelets = st.number_input("Plaquetas (x10³/μL)", min_value=0.0, max_value=1000.0, value=None, step=1.0)
        inr = st.number_input("INR", min_value=0.0, max_value=10.0, value=None, step=0.1,
                             help="Razón Normalizada Internacional")
    with col2:
        d_dimer = st.number_input("Dímero D (mg/L)", min_value=0.0, max_value=50.0, value=None, step=0.1)
        fibrinogen = st.number_input("Fibrinógeno (mg/dL)", min_value=0.0, max_value=1000.0, value=None, step=1.0)
    
    st.markdown("---")
    st.subheader("🧠 Sistema Neurológico")
    
    col1, col2 = st.columns(2)
    with col1:
        gcs = st.number_input("Escala de Glasgow (GCS)", min_value=3, max_value=15, value=15, step=1,
                             help="Escala de Coma de Glasgow (3-15)")
    with col2:
        pupillary_reactivity = st.selectbox(
            "Reactividad Pupilar",
            ["Reactiva", "Disminuida", "No reactiva"],
            index=0
        )
    
    st.markdown("---")
    
    # Botón de cálculo
    submitted = st.form_submit_button("🔍 CALCULAR SCORE PHOENIX", use_container_width=True, type="primary")

# Procesamiento y resultados
if submitted:
    # Preparar datos del paciente
    patient_data = {
        'age_years': age_years,
        'age_months': age_months,
        'pao2': pao2,
        'spo2': spo2,
        'fio2': fio2,
        'mechanical_ventilation': mechanical_ventilation == "Sí",
        'map': map,
        'lactate': lactate,
        'vasopressors': vasopressors,
        'platelets': platelets,
        'inr': inr,
        'd_dimer': d_dimer,
        'fibrinogen': fibrinogen,
        'gcs': gcs,
        'pupillary_reactivity': pupillary_reactivity
    }
    
    # Calcular score
    results = calculate_phoenix_score(patient_data)
    
    st.markdown("---")
    st.markdown("## 📊 RESULTADOS")
    
    # Mostrar score total en grande
    col1, col2 = st.columns([1, 2])
    with col1:
        st.markdown(f'<div class="big-score">{results["total_score"]}</div>', unsafe_allow_html=True)
        st.markdown("### **Score Total Phoenix**")
    
    with col2:
        # Desglose por sistemas
        st.markdown("### Desglose por Sistemas:")
        st.markdown(f'<div class="system-score">🫁 Respiratorio: {results["respiratory_score"]}/3</div>', 
                   unsafe_allow_html=True)
        st.markdown(f'<div class="system-score">❤️ Cardiovascular: {results["cardiovascular_score"]}/3</div>', 
                   unsafe_allow_html=True)
        st.markdown(f'<div class="system-score">🩸 Coagulación: {results["coagulation_score"]}/3</div>', 
                   unsafe_allow_html=True)
        st.markdown(f'<div class="system-score">🧠 Neurológico: {results["neurological_score"]}/3</div>', 
                   unsafe_allow_html=True)
    
    # Alerta visual según el resultado
    st.markdown("---")
    
    if results['has_septic_shock']:
        st.markdown(
            f'<div class="alert-red">⚠️ {results["diagnosis"]} - {results["risk_level"]} ⚠️</div>',
            unsafe_allow_html=True
        )
    elif results['has_sepsis']:
        st.markdown(
            f'<div class="alert-orange">⚠️ {results["diagnosis"]} - {results["risk_level"]} ⚠️</div>',
            unsafe_allow_html=True
        )
    else:
        st.markdown(
            f'<div class="alert-green">✓ {results["diagnosis"]}</div>',
            unsafe_allow_html=True
        )
    
    # Checklist de la Hora Dorada (condicional)
    if results['has_sepsis'] or results['has_septic_shock']:
        st.markdown("---")
        st.markdown("## ⏰ CHECKLIST DE LA HORA DORADA")
        st.info("Complete las siguientes acciones según el protocolo de su institución")
        
        checklist_items = [
            ("Obtener acceso vascular (5 min)", "Acceso vascular"),
            ("Iniciar monitorización cardiopulmonar", "Monitorización"),
            ("Extraer Hemocultivos (antes de ATB)", "Hemocultivos"),
            ("Medir Lactato y Gases", "Lactato y Gases"),
            ("Administrar Bolo de Líquidos (10-20 ml/kg) si hay shock", "Bolo de Líquidos"),
            ("Administrar Antibióticos de amplio espectro", "Antibióticos"),
            ("Consultar a UCIP", "Consulta UCIP")
        ]
        
        # Crear checkboxes para el checklist
        checklist_state = {}
        for item_text, item_key in checklist_items:
            checklist_state[item_key] = st.checkbox(item_text, key=f"check_{item_key}")
        
        # Sugerencia de antibióticos
        if results['has_sepsis'] or results['has_septic_shock']:
            st.markdown("---")
            st.markdown("### 💊 Sugerencia de Antibióticos (según protocolo):")
            st.markdown("""
            - **Ceftriaxona**: 50-100 mg/kg/día IV (máx 2g/dosis)
            - **Vancomicina**: 15 mg/kg/dosis IV cada 6-8 horas (ajustar según niveles)
            - Considerar cobertura adicional según factores de riesgo locales
            """)
            
            # Nota sobre antibióticos
            st.warning("⚠️ **IMPORTANTE**: Administrar antibióticos dentro de la primera hora tras el reconocimiento de sepsis/shock. Ajustar según protocolo local y sensibilidad antibiótica.")

# Disclaimer al final
st.markdown("---")
st.markdown("---")
st.markdown("""
<div style='text-align: center; padding: 20px; background-color: #f0f0f0; border-radius: 10px;'>
    <p style='font-size: 14px; color: #666;'>
        <strong>⚠️ DISCLAIMER MÉDICO:</strong><br>
        Esta herramienta es de apoyo clínico y <strong>NO sustituye el juicio clínico profesional</strong>.<br>
        Los resultados deben ser interpretados en el contexto clínico completo del paciente.<br>
        Siempre consulte con el equipo médico especializado antes de tomar decisiones terapéuticas.
    </p>
    <p style='font-size: 12px; color: #999; margin-top: 10px;'>
        Basado en: Phoenix Sepsis Criteria (2024) | JAMA Network
    </p>
</div>
""", unsafe_allow_html=True)

