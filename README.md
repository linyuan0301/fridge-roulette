# fridge-roulette

Tell it what's in your fridge. Get 3 recipe ideas for tonight.

## Setup

```bash
pip install -r requirements.txt
export OPENAI_API_KEY=sk-...
```

## Usage

Pass your ingredients as arguments — space-separated, comma-separated, or mixed:

```bash
python main.py egg tomato cheese onion garlic
python main.py "egg, tomato, cheese, onion"
python main.py egg,tomato,cheese,onion
```

### Flags

| Flag | Short | Description |
|------|-------|-------------|
| `--vegetarian` | `-v` | Only vegetarian dishes |
| `--quick` | `-q` | Only dishes ready in ≤30 minutes |

### Examples

```bash
# Basic
python main.py egg tomato spinach garlic olive-oil

# Vegetarian only
python main.py tofu broccoli soy-sauce ginger --vegetarian

# Quick weeknight meal
python main.py chicken breast lemon garlic butter --quick

# Both filters
python main.py egg cheese onion mushroom --vegetarian --quick
```

## Output

Each dish shows:
- **Name** and estimated cook time
- **Ingredients** — green ✓ for what you have, red ✗ for what you need to buy
- **5-step instructions** in a color-coded panel

## Make it a global command (optional)

```bash
pip install --editable .
# then run: fridge-roulette egg tomato cheese
```

Add a `pyproject.toml` or `setup.py` with an entry point if you want the `fridge-roulette` command globally available.
