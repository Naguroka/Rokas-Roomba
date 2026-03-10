import discord
from discord.ext import commands
import random
import os
import aiohttp # Required for asynchronous HTTP requests
import asyncio # To add a delay for rate-limiting

# --- BOT CONFIGURATION ---
# Load token from token.txt
def load_token():
    try:
        with open("token.txt", "r") as f:
            return f.read().strip()
    except FileNotFoundError:
        print("ERROR: token.txt not found. Please create it and add your bot token.")
        return None
    except Exception as e:
        print(f"ERROR: Could not read token from token.txt: {e}")
        return None

TOKEN = load_token()
# Switched to a different, more reliable random word API
RANDOM_WORD_API_URL = "https://random-words-api.vercel.app/word" 

# --- BOT SETUP ---
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)

# --- API HELPER FUNCTIONS ---

async def fetch_random_word(session):
    """
    Fetches a single random English word from the new API.
    Returns a single word string or None if an error occurs.
    """
    try:
        async with session.get(RANDOM_WORD_API_URL) as response:
            if response.status == 200:
                data = await response.json()
                # Handle inconsistent API response:
                # Sometimes it's a list: [{"word": "...", ...}]
                if isinstance(data, list) and data and 'word' in data[0]:
                    return data[0]['word']
                # Sometimes it's a single dictionary: {"word": "...", ...}
                elif isinstance(data, dict) and 'word' in data:
                    return data['word']
                else:
                    print(f"Unexpected format from random word API: {data}")
                    return None
            # Handle rate limits gracefully
            elif response.status == 429:
                print("Rate limited by the random word API. Waiting before retry.")
                await asyncio.sleep(2) # Wait 2 seconds if we get rate limited
                return None
            else:
                print(f"Random Word API Error: {response.status} - {await response.text()}")
                return None
    except aiohttp.ClientError as e:
        print(f"AIOHTTP Error fetching random words: {e}")
        return None
    except Exception as e:
        print(f"General Error fetching random words: {e}")
        return None

async def fetch_word_details(session, lang_code, word_to_fetch):
    """
    Fetches word, function, and definition from the dictionary API (dictionaryapi.dev).
    Returns a dictionary with these details or None if a definition is not found or an error occurs.
    """
    api_url = f"https://api.dictionaryapi.dev/api/v2/entries/{lang_code}/{word_to_fetch}"
    try:
        async with session.get(api_url) as response:
            if response.status == 200:
                data = await response.json()
                if data and isinstance(data, list):
                    word_data = data[0] 
                    
                    word = word_data.get("word", word_to_fetch)
                    part_of_speech = "N/A"
                    definition_text = "N/A"

                    if word_data.get("meanings"):
                        for meaning in word_data["meanings"]:
                            current_pos = meaning.get("partOfSpeech", "")
                            if part_of_speech == "N/A" and current_pos:
                                part_of_speech = current_pos
                            
                            if meaning.get("definitions"):
                                for def_obj in meaning["definitions"]:
                                    if definition_text == "N/A" and def_obj.get("definition"):
                                        definition_text = def_obj.get("definition")
                                        break 
                            if definition_text != "N/A":
                                break 
                    
                    if definition_text == "N/A":
                        return None

                    return {
                        "word": word,
                        "function": part_of_speech.capitalize() if part_of_speech and part_of_speech != "N/A" else "N/A",
                        "definition": definition_text
                    }
                else: 
                    return None 
            elif response.status == 404: 
                return None 
            else: 
                print(f"Dictionary API Error for '{word_to_fetch}' in '{lang_code}': {response.status} - {await response.text()}")
                return None
    except aiohttp.ClientError as e:
        print(f"AIOHTTP Error fetching details for '{word_to_fetch}': {e}")
        return None
    except Exception as e:
        print(f"General Error fetching details for '{word_to_fetch}': {e}")
        return None

# --- EVENT HANDLERS ---
@bot.event
async def on_ready():
    if TOKEN: 
        print(f'{bot.user.name} (Roka\'s Roomba) has connected to Discord!')
        print(f'Bot ID: {bot.user.id}')
        await bot.change_presence(activity=discord.Game(name="!vocab | !helpme"))
    else:
        print("Bot token not loaded. Bot cannot connect.")


# --- COMMANDS ---
@bot.command(
    name='vocab',
    aliases=['voc', 'v'],
    help="Provides 3 random vocabulary words with definitions. Usage: !vocab [definition_lang_code]"
)
async def vocab_command(ctx, definition_lang_code: str = "en"):
    definition_lang_code = definition_lang_code.lower()
    num_words_to_display = 3
    collected_details = []
    attempts = 0
    max_attempts = 40 # Increased max attempts

    embed = discord.Embed(
        title="📚 Roka's Roomba Vocabulary Service!",
        description=f"Searching for {num_words_to_display} words with definitions in **{definition_lang_code.upper()}**...",
        color=discord.Color.purple()
    )
    embed.set_footer(text="Keep learning! | Roka's Roomba")
    embed.set_thumbnail(url="https://i.imgur.com/zYmH7T9.png")
    message = await ctx.send(embed=embed)

    async with aiohttp.ClientSession() as session: 
        while len(collected_details) < num_words_to_display and attempts < max_attempts:
            attempts += 1
            word_to_check = await fetch_random_word(session)

            if word_to_check:
                # print(f"Attempt {attempts}: Checking word '{word_to_check}'...") # For debugging
                details = await fetch_word_details(session, definition_lang_code, word_to_check)
                
                if details:
                    is_duplicate = any(existing_detail["word"].lower() == details["word"].lower() for existing_detail in collected_details)
                    if not is_duplicate:
                        collected_details.append(details)
            
            # Add a small delay to prevent rate-limiting on both APIs
            await asyncio.sleep(0.25)


    if len(collected_details) >= num_words_to_display:
        final_embed = discord.Embed(
            title="📚 Roka's Roomba Vocabulary Service!",
            description=f"Here are your {num_words_to_display} words (definitions in **{definition_lang_code.upper()}**):",
            color=discord.Color.purple()
        )
        final_embed.set_footer(text="Keep learning! | Roka's Roomba")
        final_embed.set_thumbnail(url="https://i.imgur.com/zYmH7T9.png")

        for item in collected_details:
            final_embed.add_field(
                name=f"**{item['word'].capitalize()}** ({item['function']})", 
                value=f"**Definition:** {item['definition']}",
                inline=False 
            )
        await message.edit(embed=final_embed)
    else:
        error_embed = discord.Embed(
            title="📚 Roka's Roomba Vocabulary Service!",
            description=f"Sorry, I tried my best but couldn't find {num_words_to_display} unique words with definitions after {attempts} attempts. The APIs might be down or having issues. Please try again later.",
            color=discord.Color.red()
        )
        error_embed.set_footer(text="Keep learning! | Roka's Roomba")
        error_embed.set_thumbnail(url="https://i.imgur.com/zYmH7T9.png")
        await message.edit(embed=error_embed)


@bot.command(name='helpme')
async def custom_help(ctx):
    embed = discord.Embed(
        title="Roka's Roomba Help",
        description="Hi! I'm Roka's Roomba, here to help you learn new words!",
        color=discord.Color.green() 
    )
    embed.add_field(
        name="`!vocab [definition_language_code]` (or `!voc`, `!v`)",
        value="Get 3 random English words with their definitions.\n"
              "The optional `definition_language_code` (e.g., `en`, `es`, `fr`) attempts to fetch definitions in that language.\n"
              "Example: `!vocab` (English words, English definitions)\n"
              "Example: `!vocab es` (English words, Spanish definitions if available)\n",
        inline=False
    )
    embed.add_field(
        name="`!helpme`",
        value="Shows this help message.",
        inline=False
    )
    embed.set_footer(text="Let's expand our vocabulary together!")
    await ctx.send(embed=embed)

# --- ERROR HANDLING ---
@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        await ctx.send("Oops! I don't recognize that command. Try `!helpme` to see what I can do.")
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.send("It looks like you missed an argument for that command. Check `!helpme` for usage.")
    elif isinstance(error, commands.BadArgument):
        await ctx.send("You provided an invalid argument. Check `!helpme` for usage.")
    else:
        print(f'An error occurred: {error}') 
        error_message = f"An unexpected error occurred: `{type(error).__name__}`."
        if hasattr(error, 'original'): 
            error_message += f"\nOriginal error: `{type(error.original).__name__}: {str(error.original)[:100]}`"
        
        try:
            await ctx.send(error_message)
        except discord.errors.HTTPException:
            await ctx.send("An unexpected and unreportable error occurred. Sorry!")

# --- RUN THE BOT ---
if __name__ == "__main__":
    if TOKEN: 
        try:
            bot.run(TOKEN)
        except discord.errors.LoginFailure:
            print("ERROR: Login failed. Make sure your bot token in token.txt is correct and valid.")
            print("Also, ensure you have enabled the necessary Privileged Gateway Intents (like Message Content) in your bot's application page on the Discord Developer Portal.")
        except aiohttp.ClientConnectorError as e: 
            print(f"ERROR: AIOHTTP Connection Error. This might be a network issue or the APIs are down. Details: {e}")
        except Exception as e:
            print(f"ERROR: An error occurred while trying to run the bot: {e}")
    else:
        print("Bot will not start as the token could not be loaded.")
