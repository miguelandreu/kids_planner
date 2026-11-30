import argparse
import asyncio
import os

from dotenv import load_dotenv
from pydantic import BaseModel, Field

from agents import Agent, Runner, WebSearchTool

from .prompts import build_instructions
from .weather_tool import get_weekend_weather
from .email_sender_tool import send_email

MAX_TURNS = 25  # el defecto del SDK es 10; las búsquedas web consumen varios turnos


class WeekendPlanEmail(BaseModel):
    """Correo que redacta el agente. Lo envía después send_email, fuera del agente."""

    has_plans: bool = Field(
        description="false si no hay planes disponibles para el fin de semana: en ese caso no se envía ningún correo.")
    subject: str = Field(
        description="Asunto del correo, breve y concreto (máx. ~80 caracteres). No puede estar vacío si has_plans es true.")
    body: str = Field(
        description="Contenido en texto plano, siempre obligatorio. Empieza con una línea resumen del tiempo del fin "
                    "de semana y estructúralo por día y por franja (mañana, tarde). Para cada plan incluye: nombre, "
                    "lugar o municipio, si es de interior o exterior, por qué encaja con el tiempo previsto y, si lo "
                    "tienes, el enlace. Si has_plans es false, explica brevemente por qué no hay planes.")
    html_body: str | None = Field(
        description="Versión HTML del mismo contenido que body, con títulos por día y enlaces clicables. "
                    "null si no estás seguro de generar HTML válido o si has_plans es false.")


async def run() -> WeekendPlanEmail:

    model = os.getenv("OPENAI_MODEL") or "gpt-6-luna"


    agent = Agent(
        name="Planes con niños",
        instructions=build_instructions(),
        model=model,
        tools=[get_weekend_weather, WebSearchTool()],
        output_type=WeekendPlanEmail,
    )

    result = await Runner.run(
        agent,
        "¿Qué podemos hacer este fin de semana con dos niños de 2 y 5 años?",
        max_turns=MAX_TURNS,
    )

    return result.final_output


def main():
    parser = argparse.ArgumentParser(description="Planes con niños para el fin de semana")
    parser.add_argument("--dry-run", action="store_true",
                        help="imprime el email en vez de enviarlo (equivale a DRY_RUN=1)")
    args = parser.parse_args()

    load_dotenv()
    if args.dry_run:
        os.environ["DRY_RUN"] = "1"
    plan = asyncio.run(run())

    # El envío es código determinista: una sola llamada, sin coste de tokens. Si falla,
    # la excepción se propaga y el proceso termina con código 1.
    if not plan.has_plans:
        print(plan.body)
        print("Sin planes disponibles: no se envió correo.")
        return
    print(send_email(plan.subject, plan.body, plan.html_body))


if __name__ == "__main__":
    main()