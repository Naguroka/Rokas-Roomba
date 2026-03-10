# Rokas Roomba (Vocabulary Discord Bot)

A Discord bot that enriches your vocabulary by fetching random words and providing comprehensive definitions, synonyms, and translations. Built using `discord.py` and public dictionary APIs.

## Features

- Fetches completely random vocabulary words on command
- Retrieves detailed definitions, parts of speech, and example sentences
- Supports multi language definitions and translations
- Elegant rich embed formatting in Discord
- Asynchronous API requests for fast response times

## Tech Stack

- Python 3.10+
- `discord.py`
- `aiohttp` (for async web requests)

## Prerequisites

- Python 3.10 or higher
- A Discord Bot Token

## Installation

1. Clone this repository:
```bash
git clone https://github.com/Naguroka/Rokas-Roomba.git
cd Rokas-Roomba
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Configure your bot token:
   - Copy `token.example.txt` to `token.txt`
   - Paste your Discord bot token inside the file on a single line.

## Usage

**Start the bot:**
```bash
python main.py
```

**Discord Commands:**
- `!vocab` : The bot will reply with a random word, its definition, and a usage example.
- `!helpme` : Displays detailed help about available commands.

## Project Structure

```
Rokas Roomba/
  main.py             # Core bot logic and API handlers
  token.example.txt   # Token configuration template
  requirements.txt    # Python dependencies
```
