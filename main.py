#!/usr/bin/env python3
"""fridge-roulette: Tell it what's in your fridge, get 3 recipe ideas."""

import json
import os
import re
import sys

import click
from openai import OpenAI
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich import box

DISH_COLORS = ["cyan", "magenta", "yellow"]

console = Console()


def parse_ingredients(raw: str) -> list[str]:
    """Accept comma-separated or space-separated (or mixed) ingredient list."""
    parts = re.split(r"[,\s]+", raw.strip())
    return [p.strip() for p in parts if p.strip()]


def build_prompt(ingredients: list[str], vegetarian: bool, quick: bool) -> str:
    constraints = []
    if vegetarian:
        constraints.append("All dishes must be vegetarian (no meat, no seafood).")
    if quick:
        constraints.append("All dishes must be completable in 30 minutes or less.")

    constraint_block = "\n".join(constraints) if constraints else "No special constraints."

    return f"""You are a creative home cook assistant.

The user has these ingredients in their fridge/pantry:
{", ".join(ingredients)}

Constraints:
{constraint_block}

Generate exactly 3 dish ideas they could make tonight.

Respond with a JSON array (no markdown, no code block, raw JSON only) of exactly 3 objects.
Each object must have these fields:
- "name": string — dish name
- "time_minutes": integer — estimated cook time in minutes
- "have": array of strings — ingredients from the user's list that this dish uses
- "need": array of strings — additional ingredients not in the user's list (keep it minimal)
- "steps": array of exactly 5 strings — concise step-by-step instructions

Example shape:
[
  {{
    "name": "...",
    "time_minutes": 20,
    "have": ["egg", "onion"],
    "need": ["soy sauce"],
    "steps": ["step 1", "step 2", "step 3", "step 4", "step 5"]
  }}
]
"""


def call_openai(prompt: str) -> list[dict]:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        console.print("[bold red]Error:[/] OPENAI_API_KEY environment variable not set.")
        sys.exit(1)

    client = OpenAI(api_key=api_key)

    with console.status("[bold green]Asking the kitchen oracle...[/]", spinner="dots"):
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.9,
        )

    raw = response.choices[0].message.content.strip()

    # Strip markdown code fences if model wrapped it anyway
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)

    try:
        dishes = json.loads(raw)
    except json.JSONDecodeError as e:
        console.print(f"[bold red]Failed to parse API response:[/] {e}")
        console.print(f"[dim]{raw}[/]")
        sys.exit(1)

    return dishes


def render_dishes(dishes: list[dict], color: str, index: int) -> None:
    dish = dishes[index]
    name = dish.get("name", "Unknown Dish")
    time_min = dish.get("time_minutes", "?")
    have = dish.get("have", [])
    need = dish.get("need", [])
    steps = dish.get("steps", [])

    # Title line
    title = Text()
    title.append(f" {index + 1}. {name} ", style=f"bold {color}")
    title.append(f"  ⏱ {time_min} min", style="dim")

    # Ingredients block
    ingr_text = Text()
    ingr_text.append("Ingredients\n", style="bold white")
    for item in have:
        ingr_text.append(f"  ✓ {item}\n", style="bold green")
    for item in need:
        ingr_text.append(f"  ✗ {item}  ← need to buy\n", style="bold red")

    # Steps block
    steps_text = Text()
    steps_text.append("Steps\n", style="bold white")
    for i, step in enumerate(steps, 1):
        steps_text.append(f"  {i}. ", style=f"bold {color}")
        steps_text.append(f"{step}\n", style="white")

    body = Text.assemble(ingr_text, "\n", steps_text)

    console.print(
        Panel(
            body,
            title=title,
            border_style=color,
            box=box.ROUNDED,
            padding=(1, 2),
        )
    )


@click.command()
@click.argument("ingredients", nargs=-1, required=False)
@click.option(
    "--vegetarian", "-v",
    is_flag=True,
    default=False,
    help="Only show vegetarian dishes.",
)
@click.option(
    "--quick", "-q",
    is_flag=True,
    default=False,
    help="Only show dishes ready in 30 minutes or less.",
)
def main(ingredients, vegetarian, quick):
    """
    FRIDGE ROULETTE — spin the wheel, cook tonight.

    Pass your ingredients as arguments (space or comma separated):

    \b
        fridge-roulette egg tomato cheese onion
        fridge-roulette "egg, tomato, cheese, onion"
        fridge-roulette egg,tomato,cheese --vegetarian --quick

    OPENAI_API_KEY must be set in your environment.
    """
    # Collect all args and re-split (handles "a,b c" mixed input)
    raw_combined = " ".join(ingredients)
    parsed = parse_ingredients(raw_combined)

    if not parsed:
        console.print(
            "[bold yellow]No ingredients provided.[/] "
            "Tell me what's in your fridge!\n"
            "Example: [cyan]fridge-roulette egg tomato cheese[/]"
        )
        sys.exit(1)

    # Header
    console.print()
    console.print(
        Panel(
            "[bold white]FRIDGE ROULETTE[/]\n[dim]Let's see what you can cook tonight[/]",
            border_style="bright_white",
            box=box.DOUBLE,
            padding=(0, 4),
        )
    )

    flags = []
    if vegetarian:
        flags.append("[green]vegetarian[/]")
    if quick:
        flags.append("[yellow]≤30 min[/]")
    if flags:
        console.print(f"  Filters: {' · '.join(flags)}")

    ingr_display = ", ".join(parsed)
    console.print(f"  Ingredients: [dim]{ingr_display}[/]\n")

    prompt = build_prompt(parsed, vegetarian, quick)
    dishes = call_openai(prompt)

    if not isinstance(dishes, list) or len(dishes) == 0:
        console.print("[bold red]Unexpected response format from API.[/]")
        sys.exit(1)

    console.print(f"  [bold]Here are [green]{len(dishes)}[/] dishes you could make:[/]\n")

    for i in range(len(dishes)):
        color = DISH_COLORS[i % len(DISH_COLORS)]
        render_dishes(dishes, color, i)

    console.print()
    console.print("[dim]  Bon appétit! 🍳[/]\n")


if __name__ == "__main__":
    main()
