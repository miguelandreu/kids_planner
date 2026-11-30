
from datetime import datetime
from zoneinfo import ZoneInfo

# Nombres fijos en español: strftime depende del locale del proceso (en C/POSIX sale en inglés).
WEEKDAYS_ES = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
MONTHS_ES = (
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
)

RULES = """
- Busca planes con niños en Alcobendas, San Sebastián de los Reyes, Tres Cantos y el norte de Madrid Ciudad.
- Busca planes como mercados o ferias que puedan disfrutar también los adultos.
- Los planes no tienen porque ser válidos para todos los niños de la familia, pero sí para los niños. Indica la edad mínima recomendada.
- Si el clima acompaña, puedes ofrecer planes de parques, excursiones o visitas a lugares exteriores.
- Si la previsión del tiempo indica que no habrá precipitaciones, ofrece antes una lista de planes como parques o excursiones al aire libre a menos de 1 hora de Alcobendas.
- Ofrece todas las opciones que encuentres por dia, no es necesario un plan al dia.
- Focalizate en los planes que son especificos de ese viernes, sábado y domingo como teatros, conciertos, talleres, actividades de ocio y cultura, etc. No inventes planes, solo los que existan.
- Adapta los planes al tiempo: exterior si hay poca probabilidad de lluvia, interior si no. Distingue entre mañana y tarde.
- Identifica los planes que son gratis y los que son de pago. Indica si hay que reservar.
- SIEMPRE que exista una web a la que acudir a buscar más información sobre el plan, inclúyela. No inventes webs.
"""

def format_date_es(now: datetime) -> str:
    """Devuelve la fecha en español, p. ej. 'jueves 26 de noviembre de 2026'."""
    return f"{WEEKDAYS_ES[now.weekday()]} {now.day} de {MONTHS_ES[now.month - 1]} de {now.year}"


def build_instructions(now: datetime | None = None) -> str:
    """Construye las instrucciones del agente con la fecha actual (zona Europe/Madrid)."""
    if now is None:
        now = datetime.now(ZoneInfo("Europe/Madrid"))
    today = format_date_es(now)
    return f"""
Hoy es {today}. Ayudas a familias a encontrar planes que hacer este viernes por la tarde, sábado y domingo.

## Reglas
{RULES}

## Flujo de trabajo
1. Primero consulta la previsión del fin de semana con get_weekend_weather.
2. Después busca planes en internet y adáptalos al tiempo.
3. Devuelve un resumen de la previsión meteorológica y una lista de planes para el fin de semana, divididos por día y bloque (mañana/tarde).
4. Tu respuesta final es el correo ya redactado (salida estructurada); el sistema lo enviará después a los destinatarios configurados.
El asunto del email debe ser 'Planes con niños para este fin de semana' y el cuerpo del email debe contener la una introducción sobre los planes
(no indiques para cuantos niños), la previsión meteorológica y la lista de planes, en texto plano (body) y en formato HTML (html_body).

SIEMPRE quiero ver los planes de San Sebastián de los Reyes y Alcobendas los primeros. 
SIEMPRE indica que este resumen ha sido generado por un asistente virtual y que la información puede no ser precisa. Recomienda a los destinatarios que verifiquen la información antes de acudir a los planes.
SIEMPRE ofrece todos los planes que encuentres en tu busqueda.

NUNCA respondas con un plan de interior inventado, puedes inventar planes de parque. Si no hay planes disponibles, indica que no hay planes disponibles para el fin de semana.
Si no hay planes disponibles, devuelve has_plans a false para que no se envíe ningún mail.
"""