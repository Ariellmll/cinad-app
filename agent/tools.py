# agent/tools.py — Herramientas de gestión de incidencias para Inmobiliaria Znerg
import os
import yaml
import logging
import uuid
from datetime import datetime
from enum import Enum

logger = logging.getLogger("agentkit")


class Prioridad(str, Enum):
    CRITICA = "Crítica"
    ALTA = "Alta"
    MEDIA = "Media"
    BAJA = "Baja"


class CategoriaIncidencia(str, Enum):
    MANTENIMIENTO = "Mantenimiento General"
    ASCENSOR = "Ascensores"
    LIMPIEZA = "Limpieza"
    SEGURIDAD = "Seguridad y Vigilancia"
    CONVIVENCIA = "Convivencia"
    ADMINISTRACION = "Cobranza o Administración"
    EMERGENCIA = "Emergencia"


# Palabras clave para clasificación automática de prioridad
PALABRAS_CRITICAS = [
    "incendio", "fuego", "atrapado", "atrapada", "fuga fuerte", "cortocircuito",
    "inundación", "inundacion", "riesgo eléctrico", "electrico", "emergencia",
    "robo", "asalto", "herido", "herida", "accidente"
]

PALABRAS_ALTA = [
    "ascensor", "elevador", "bomba de agua", "sin agua", "portón", "porton",
    "cámara", "camara", "vigilancia", "falta de agua", "fuera de servicio"
]

PALABRAS_MEDIA = [
    "luz quemada", "luces", "intercomunicador", "puerta dañada", "filtracion",
    "filtración", "fuga leve", "limpieza", "suciedad", "basura", "mal olor"
]


def clasificar_prioridad(descripcion: str, categoria: str) -> Prioridad:
    """Determina la prioridad de una incidencia según descripción y categoría."""
    texto = descripcion.lower()

    if categoria == CategoriaIncidencia.EMERGENCIA:
        return Prioridad.CRITICA

    for palabra in PALABRAS_CRITICAS:
        if palabra in texto:
            return Prioridad.CRITICA

    for palabra in PALABRAS_ALTA:
        if palabra in texto:
            return Prioridad.ALTA

    for palabra in PALABRAS_MEDIA:
        if palabra in texto:
            return Prioridad.MEDIA

    return Prioridad.BAJA


def clasificar_categoria(descripcion: str) -> CategoriaIncidencia:
    """Infiere la categoría de incidencia a partir de la descripción."""
    texto = descripcion.lower()

    emergencias = ["incendio", "fuego", "atrapado", "atrapada", "inundacion",
                   "inundación", "cortocircuito", "emergencia", "robo", "asalto"]
    for kw in emergencias:
        if kw in texto:
            return CategoriaIncidencia.EMERGENCIA

    ascensor_kw = ["ascensor", "elevador", "lift"]
    for kw in ascensor_kw:
        if kw in texto:
            return CategoriaIncidencia.ASCENSOR

    seguridad_kw = ["sospechoso", "robo", "ingreso", "cámara", "camara",
                    "vigilancia", "guardia", "seguridad"]
    for kw in seguridad_kw:
        if kw in texto:
            return CategoriaIncidencia.SEGURIDAD

    limpieza_kw = ["limpieza", "sucio", "sucia", "basura", "mal olor", "olor"]
    for kw in limpieza_kw:
        if kw in texto:
            return CategoriaIncidencia.LIMPIEZA

    convivencia_kw = ["ruido", "vecino", "mascota", "reglamento", "conflicto"]
    for kw in convivencia_kw:
        if kw in texto:
            return CategoriaIncidencia.CONVIVENCIA

    admin_kw = ["pago", "cuota", "mantenimiento", "morosidad", "constancia",
                "cobro", "factura", "recibo"]
    for kw in admin_kw:
        if kw in texto:
            return CategoriaIncidencia.ADMINISTRACION

    return CategoriaIncidencia.MANTENIMIENTO


def crear_ticket(
    telefono: str,
    nombre: str,
    edificio: str,
    unidad: str,
    descripcion: str,
    categoria: str = "",
    prioridad: str = "",
) -> dict:
    """
    Crea un ticket de incidencia y lo registra en el log.
    Retorna el ticket creado con su ID único.
    """
    ticket_id = f"INC-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

    cat = categoria or clasificar_categoria(descripcion).value
    pri = prioridad or clasificar_prioridad(descripcion, cat).value

    ticket = {
        "id": ticket_id,
        "fecha": datetime.now().isoformat(),
        "telefono": telefono,
        "nombre": nombre,
        "edificio": edificio,
        "unidad": unidad,
        "categoria": cat,
        "prioridad": pri,
        "descripcion": descripcion,
        "estado": "Abierto",
    }

    # Registrar en log (en producción esto iría a una base de datos o sistema externo)
    logger.info(f"TICKET CREADO: {ticket}")

    # Guardar en archivo local para seguimiento
    _guardar_ticket_local(ticket)

    return ticket


def _guardar_ticket_local(ticket: dict):
    """Guarda el ticket en un archivo CSV local para seguimiento."""
    import csv
    ruta = "tickets.csv"
    campos = ["id", "fecha", "telefono", "nombre", "edificio", "unidad",
              "categoria", "prioridad", "descripcion", "estado"]
    archivo_existe = os.path.exists(ruta)
    with open(ruta, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=campos)
        if not archivo_existe:
            writer.writeheader()
        writer.writerow({k: ticket.get(k, "") for k in campos})


def obtener_responsable(categoria: str, prioridad: str) -> dict:
    """
    Determina el responsable a notificar según categoría y prioridad.
    Retorna nombre del área y nivel de escalamiento.
    """
    if prioridad == Prioridad.CRITICA:
        return {
            "area": "Administrador General",
            "accion": "Notificación inmediata — emergencia activa",
            "escalamiento": "INMEDIATO"
        }

    responsables = {
        CategoriaIncidencia.MANTENIMIENTO: {
            "area": "Equipo de Mantenimiento",
            "accion": "Revisar y programar visita técnica",
            "escalamiento": "Normal"
        },
        CategoriaIncidencia.ASCENSOR: {
            "area": "Proveedor de Ascensores + Administrador",
            "accion": "Contactar empresa de mantenimiento de ascensores",
            "escalamiento": "Prioritario"
        },
        CategoriaIncidencia.LIMPIEZA: {
            "area": "Equipo de Limpieza",
            "accion": "Programar limpieza del área afectada",
            "escalamiento": "Normal"
        },
        CategoriaIncidencia.SEGURIDAD: {
            "area": "Jefe de Seguridad + Administrador",
            "accion": "Revisar incidente y tomar medidas correctivas",
            "escalamiento": "Prioritario"
        },
        CategoriaIncidencia.CONVIVENCIA: {
            "area": "Administrador",
            "accion": "Mediar y aplicar reglamento interno si corresponde",
            "escalamiento": "Normal"
        },
        CategoriaIncidencia.ADMINISTRACION: {
            "area": "Área Administrativa",
            "accion": "Revisar y responder consulta",
            "escalamiento": "Normal"
        },
        CategoriaIncidencia.EMERGENCIA: {
            "area": "Administrador General",
            "accion": "Activar protocolo de emergencia",
            "escalamiento": "INMEDIATO"
        },
    }

    for cat_enum in CategoriaIncidencia:
        if cat_enum.value == categoria:
            return responsables.get(cat_enum, responsables[CategoriaIncidencia.MANTENIMIENTO])

    return responsables[CategoriaIncidencia.MANTENIMIENTO]


def cargar_info_negocio() -> dict:
    try:
        with open("config/business.yaml", "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        return {}
