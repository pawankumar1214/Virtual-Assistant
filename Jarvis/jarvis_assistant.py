import speech_recognition as sr
import pyttsx3
import datetime
import webbrowser
import requests
import pywhatkit
import pyjokes
import os
import time

# ============= CONFIG =============

WEATHER_API_KEY = "Add your OpenWeatherMap API key here"  # Replace with your OpenWeatherMap API key
NEWS_API_KEY = "Add your NewsAPI key here"  # Replace with your NewsAPI key

NEWS_COUNTRY = "in" 

WAKE_WORD = "jarvis"


# Initialize text-to-speech engine
import edge_tts
import asyncio
import pygame

async def speak_async(text):
    voice = "en-US-JennyNeural"   
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save("tts_output.mp3")

    pygame.mixer.init()
    pygame.mixer.music.load("tts_output.mp3")
    pygame.mixer.music.play()
    while pygame.mixer.music.get_busy():
        pass

def speak(text):
    print("JARVIS:", text)
    asyncio.run(speak_async(text))



def take_command(timeout=5, phrase_time_limit=7):
    """
    Listen from the microphone and return recognized text.
    Returns "" on failure.
    """
    r = sr.Recognizer()
    with sr.Microphone() as source:
        print("Listening...")
        r.adjust_for_ambient_noise(source, duration=0.5)
        try:
            audio = r.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
            print("Recognizing...")
            query = r.recognize_google(audio, language='en-IN')
            print(f"You said: {query}")
            return query
        except sr.WaitTimeoutError:
            print("Listening timed out.")
            return ""
        except sr.UnknownValueError:
            print("Could not understand audio.")
            return ""
        except sr.RequestError as e:
            print(f"Could not request results; {e}")
            speak("Network error while recognizing your voice.")
            return ""


# ============= FEATURE HELPERS =============

def get_weather(city):
    """Get weather info for a city using OpenWeatherMap."""
    if not WEATHER_API_KEY:
        return "Weather API key is missing. Please add it in the code."

    try:
        url = (
            f"https://api.openweathermap.org/data/2.5/weather"
            f"?q={city}&appid={WEATHER_API_KEY}&units=metric"
        )
        print("Weather URL:", url) 
        response = requests.get(url)
        print("Weather status code:", response.status_code)  
        print("Weather raw response:", response.text[:500]) 

        data = response.json()

        # if API returned an error
        if str(data.get("cod")) != "200":
            msg = data.get("message", "Unknown error")
            return f"Sorry, I couldn't get weather for {city}. API said: {msg}"

        main = data["main"]
        weather_desc = data["weather"][0]["description"]

        temp = main["temp"]
        feels_like = main["feels_like"]
        humidity = main["humidity"]

        result = (
            f"Weather in {city} is {weather_desc}. "
            f"Temperature is {temp} degree Celsius, feels like {feels_like}. "
            f"Humidity is {humidity} percent."
        )
        return result

    except Exception as e:
        print("Weather error:", e)
        return "Sorry, I couldn't get the weather right now due to an error."



def get_news_headlines(limit=5):
    """Get top news headlines using NewsAPI.
    1) Try country top-headlines (e.g. India)
    2) If nothing found, fallback to global latest news search.
    """
    if not NEWS_API_KEY:
        return ["News API key is missing. Please add it in the code."]

    try:
        # ---------- Try country-based top headlines ----------
        url_top = (
            f"https://newsapi.org/v2/top-headlines?"
            f"country={NEWS_COUNTRY}&pageSize={limit}&apiKey={NEWS_API_KEY}"
        )
        print("News TOP URL:", url_top)
        response = requests.get(url_top)
        print("News TOP status code:", response.status_code)
        print("News TOP raw response:", response.text[:500])

        data = response.json()

        headlines = []
        if data.get("status") == "ok" and data.get("totalResults", 0) > 0:
            articles = data.get("articles", [])[:limit]
            headlines = [
                article["title"] for article in articles if article.get("title")
            ]

        # ----------  If no headlines from country, fallback to 'everything' ----------
        if not headlines:
            print("No country headlines, using fallback /everything search...")
            query = "India"  # you can change this to "technology", "sports", etc.
            url_fallback = (
                f"https://newsapi.org/v2/everything?"
                f"q={query}&pageSize={limit}&sortBy=publishedAt&language=en&apiKey={NEWS_API_KEY}"
            )
            print("News FALLBACK URL:", url_fallback)
            response_fb = requests.get(url_fallback)
            print("News FALLBACK status code:", response_fb.status_code)
            print("News FALLBACK raw response:", response_fb.text[:500])

            data_fb = response_fb.json()
            if data_fb.get("status") == "ok" and data_fb.get("totalResults", 0) > 0:
                articles_fb = data_fb.get("articles", [])[:limit]
                headlines = [
                    article["title"] for article in articles_fb if article.get("title")
                ]

        # ---------- Final result ----------
        if not headlines:
            return ["No headlines found from the API right now."]

        return headlines

    except Exception as e:
        print("News error:", e)
        return ["Sorry, something went wrong while fetching news."]




def google_search(query):
    """Open a Google search for the query."""
    url = "https://www.google.com/search?q=" + query.replace(" ", "+")
    webbrowser.open(url)
    speak(f"Here are the Google results for {query}.")


def play_youtube_song(query):
    """Play a song on YouTube using pywhatkit."""
    speak(f"Playing {query} on YouTube.")
    try:
        pywhatkit.playonyt(query)
    except Exception as e:
        print("YouTube error:", e)
        speak("Sorry, I couldn't play the song.")


def tell_time():
    now = datetime.datetime.now().strftime("%I:%M %p")
    speak(f"The time is {now}.")


def tell_date():
    today = datetime.datetime.now()
    speak(f"Today is {today.strftime('%A, %d %B %Y')}.")


def tell_joke():
    joke = pyjokes.get_joke()
    speak(joke)


def remember_note(text):
    """Save a note to a file."""
    try:
        with open("jarvis_notes.txt", "a", encoding="utf-8") as f:
            f.write(text + "\n")
        speak("Okay, I will remember that.")
    except Exception as e:
        print("Note error:", e)
        speak("Sorry, I couldn't save the note.")


def read_notes():
    """Read saved notes."""
    if not os.path.exists("jarvis_notes.txt"):
        speak("You don't have any notes saved yet.")
        return
    try:
        with open("jarvis_notes.txt", "r", encoding="utf-8") as f:
            notes = f.readlines()
        if not notes:
            speak("Your notes file is empty.")
            return
        speak("Here are your notes:")
        for line in notes[-5:]:  # last 5 notes
            speak(line.strip())
    except Exception as e:
        print("Read notes error:", e)
        speak("Sorry, I couldn't read your notes.")

# Volume UP and DOWN
def get_system_volume():
    try:
        vol = os.popen("osascript -e 'output volume of (get volume settings)'").read().strip()
        return int(vol)
    except:
        return 50  # fallback

def set_system_volume(percent):
    percent = max(0, min(100, percent))  # clamp 0–100
    os.system(f"osascript -e 'set volume output volume {percent}'")

def volume_up():
    current = get_system_volume()
    new_vol = min(100, current + 10)
    set_system_volume(new_vol)
    speak(f"Volume increased to {new_vol} percent.")

def volume_down():
    current = get_system_volume()
    new_vol = max(0, current - 10)
    set_system_volume(new_vol)
    speak(f"Volume decreased to {new_vol} percent.")

def mute_volume():
    set_system_volume(0)
    speak("Volume muted.")



# ============= COMMAND HANDLER =============

def handle_command(command):
    command = command.lower()

    # Exit completely
    if any(x in command for x in ["exit", "quit", "goodbye", "stop jarvis"]):
        speak("Goodbye. Have a great day!")
        os._exit(0)

    # Time and date
    if "time" in command:
        tell_time()
        return

    if "date" in command:
        tell_date()
        return

    # Google search
    if "search" in command and "google" in command:
        speak("What should I search on Google?")
        query = take_command()
        if query:
            google_search(query)
        else:
            speak("I did not get the search query.")
        return

    # Direct "search for X"
    if command.startswith("search for "):
        query = command.replace("search for ", "", 1)
        google_search(query)
        return

    # Weather
    if "weather" in command:
        # Try to get city from command
        city = None
        if " in " in command:
            parts = command.split(" in ", 1)
            city = parts[1].strip()

        if not city:
            speak("For which city?")
            city = take_command()

        if city:
            info = get_weather(city)
            speak(info)
        else:
            speak("I did not get the city name.")
        return

    # News
    if "news" in command or "headlines" in command:
        speak("Getting the latest headlines.")
        headlines = get_news_headlines()
        for i, h in enumerate(headlines, start=1):
            speak(f"Headline {i}: {h}")
        return

    # Play song on YouTube
    if "play" in command and ("song" in command or "music" in command or "on youtube" in command):
        speak("Which song should I play?")
        song = take_command()
        if song:
            play_youtube_song(song)
        else:
            speak("I did not get the song name.")
        return

    # Simple: "play <something>"
    if command.startswith("play "):
        song = command.replace("play ", "", 1)
        play_youtube_song(song)
        return

    # Jokes
    if "joke" in command:
        tell_joke()
        return

    # Notes / remember
    if "remember" in command or "note this" in command or "take a note" in command:
        speak("What should I remember?")
        note = take_command()
        if note:
            remember_note(note)
        else:
            speak("I did not get the note.")
        return

    if "show my notes" in command or "read my notes" in command or "notes" in command:
        read_notes()
        return

    # Open some common websites
    if "open youtube" in command:
        webbrowser.open("https://www.youtube.com")
        speak("Opening YouTube.")
        return

    if "open google" in command:
        webbrowser.open("https://www.google.com")
        speak("Opening Google.")
        return

    if "open gmail" in command:
        webbrowser.open("https://mail.google.com")
        speak("Opening Gmail.")
        return
    
    # Volume up and down
    if "volume up" in command or "increase volume" in command:
        volume_up()
        return

    if "volume down" in command or "decrease volume" in command:
        volume_down()
        return

    if "mute" in command or "silent" in command:
        mute_volume()
        return


    # Fallback: if nothing matched
    speak("I am not sure how to do that yet. You can ask me about weather, news, music, time, volume up&down or Google search.")


# ============= MAIN LOOP WITH WAKE WORD =============

def greet_user():
    hour = datetime.datetime.now().hour
    if 5 <= hour < 12:
        speak("Good morning! I am Jarvis, your virtual assistant.")
    elif 12 <= hour < 18:
        speak("Good afternoon! I am Jarvis, your virtual assistant.")
    else:
        speak("Good evening! I am Jarvis, your virtual assistant.")
    speak("Say 'Jarvis' to wake me up.")


def main():
    greet_user()

    while True:
        print(f"Waiting for wake word: {WAKE_WORD} ...")
        text = take_command(timeout=5, phrase_time_limit=4)
        if not text:
            continue

        if WAKE_WORD in text.lower():
            speak("Yes, I am listening. How can I help you?")

            # Active command loop until user says "sleep"
            while True:
                command = take_command(timeout=7, phrase_time_limit=10)
                if not command:
                    continue

                # Put Jarvis back to sleep (but program keeps running)
                if any(x in command.lower() for x in ["sleep", "go to sleep", "stop listening"]):
                    speak("Okay, I am going to sleep. Say Jarvis when you need me again.")
                    break

                handle_command(command)


if __name__ == "__main__":
    main()
