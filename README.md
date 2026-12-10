# QuoterBot

## 📋 Description

**QuoterBot** is a Telegram bot that turns any chat into a shared book of quotes. Save a message (or just some text) as
a quote, browse through your collection page by page, or get a random quote of the day.

Bot interface language: **Russian**.

## ⛓️ Requirements & Dependencies

### Operating Systems

* **Windows x64** (tested on Windows 10)

<details>
 <summary>Dependencies</summary>

The full list of dependencies is
in [requirements.txt](https://github.com/TiptevDmitry/QuoterBot/blob/master/requirements.txt).

- [Python](https://www.python.org) 3.11 - 3.14

### Async & Telegram

- [aiogram](https://github.com/aiogram/aiogram) 3.29.1 - Telegram Bot API
- [aiohttp](https://github.com/aio-libs/aiohttp) 3.14.5 - HTTP transport

### Data storage

- [aiosqlite](https://github.com/omnilib/aiosqlite) 0.22.1 - asynchronous SQLite

### Scheduler

- [apscheduler](https://github.com/agronholm/apscheduler) 3.11.3 - cron-based scheduling for automated posts
- [tzdata](https://pypi.org/project/tzdata/) / [tzlocal](https://pypi.org/project/tzlocal/) - IANA time zone database

### Configuration and validation

- [pydantic](https://github.com/pydantic/pydantic)
  2.13.4 + [pydantic-settings](https://github.com/pydantic/pydantic-settings) 2.15.0
- [python-dotenv](https://github.com/theskumar/python-dotenv) 1.2.4 - reading `.env`

</details>

## 🛠 Setup & Run

<details>
 <summary>Windows</summary>

The following commands are designed for Command Prompt (**cmd**).

### **1. Get a bot token**

1. Create a new bot in [@BotFather](https://t.me/BotFather) on Telegram with the command `/newbot`.

2. Send `/token` to get the bot token.

3. Send `/setjoingroups` -> Select your bot -> **Enable** (allows adding the bot to groups).

4. Send `/setprivacy` -> Select your bot -> **Disable** (to ensure the bot receives commands sent as replies to
   messages in a group).

* *The bot **does not require** administrator rights to work in a group.*

### **2. Install the basic tools**

* Install [Python](https://www.python.org/downloads/) 3.11 - 3.14 (during installation make sure to select "Add
  python.exe to
  PATH") and [Git](https://git-scm.com/install/windows).

### **3. Get the source code**

```bat
cd %USERPROFILE%\Desktop
git clone https://github.com/TiptevDmitry/QuoterBot
cd QuoterBot
```

### **4. Create a virtual environment and install the dependencies**

```bat
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### **5. Configure the bot**

1. Create `.env` by copying `.env.example`, then open it:

```bat
copy .env.example .env
notepad .env
```

2. Fill in BOT_TOKEN and DB_PATH (the other values can be left as they are):

```
BOT_TOKEN=1234567890:AAFJmnuH50H05MqFwJZrrpI2FTRGTFCWK68
DB_PATH=C:\Bots\QuoterBot\data\quoter.db
DEFAULT_TIMEZONE=Asia/Yekaterinburg
DEFAULT_QUOTE_TIME=09:00
SEND_RATE=25
SEND_WORKERS=10
THROTTLE_COOLDOWN=1.0
```

* `BOT_TOKEN` - the token received from [@BotFather](https://t.me/BotFather).

* `DB_PATH` - path to the SQLite database file. Missing folders and the file itself are created automatically. An
  absolute path is recommended (a relative path is resolved against the working directory of the process). The database
  will be initialized with the necessary structure.

* `DEFAULT_TIMEZONE` - default IANA time zone for chats.

* `DEFAULT_QUOTE_TIME` - default autopost time for new chats in `HH:MM` format (`00:00–23:59`).

* `SEND_RATE` - maximum number of outgoing Telegram API requests per second (sliding window). Allowed values: `1–30`.
  Recommended value: `25`.

* `SEND_WORKERS` - number of background workers that send queued autopost messages. Allowed values: `1–100`. Recommended
  value:
  `10`.

* `THROTTLE_COOLDOWN` - minimum interval (in seconds; fractional values are allowed) between commands of the same user
  in the same
  chat. Allowed values: >= `0`. Recommended value: `1.0`.

* **IMPORTANT**:
    * All variables must be present.
    * The order of the lines does not matter.
    * Unknown variables are ignored.
    * Autopost is disabled by default and must be enabled for each individual chat.
    * `DEFAULT_TIMEZONE` and `DEFAULT_QUOTE_TIME` apply only to chats that do not yet have any settings; they do not
      affect schedules that have already been saved.
    * Changes to the `.env` file take effect only after the bot is restarted.

### **6. Run the bot**

```bat
python main.py
```

*To run the bot later, use the following commands:*

```bat
cd %USERPROFILE%\Desktop\QuoterBot
.venv\Scripts\activate.bat
python main.py
```

</details>

## ⌨️ Usage

### Bot Commands

**Access legend:**

- **Access:** 👤 = any user, ✍️ = author of the quote, 🛡️ = chat administrator or creator (in a private chat every user
  is treated as an administrator).

| Command & Parameters                     | Access | Description                                                                                                                  |
|------------------------------------------|:------:|------------------------------------------------------------------------------------------------------------------------------|
| `/цитата`                                |   👤   | Show available commands. The autopost section is shown only to administrators                                                |
| `/цитата <text>`                         |   👤   | Save the text as a new quote. The author is you                                                                              |
| `/цитата` + reply to a message           |   👤   | Save the text (or caption) of the replied message. <br> The author is the author of that message                             |
| `/цитата список`                         |   👤   | List the chat's quotes, 5 per page, with `<` / `page/total` / `>` buttons. <br> The middle button refreshes the current page |
| `/цитата дня`                            |   👤   | Show a random quote of the chat                                                                                              |
| `/цитата дата <number> <date>`           |  ✍️🛡️  | Change the date of a quote by its number                                                                                     |
| `/цитата дата <date>` + reply to a quote |  ✍️🛡️  | Change the date of the quote linked to the replied message                                                                   |
| `/цитата удалить <number>`               |  ✍️🛡️  | Delete a quote by its number                                                                                                 |
| `/цитата удалить` + reply to a quote     |  ✍️🛡️  | Delete the quote linked to the replied message                                                                               |
| `/цитата дня время <time_zone> <time>`   |   🛡️   | Set the autopost schedule. <br> Default: `DEFAULT_TIMEZONE` and `DEFAULT_QUOTE_TIME` from `.env`.                            |
| `/цитата дня автопост <on/off>`          |   🛡️   | Enable or disable daily auto-posting of the quote of the day. Default: disabled.                                             |

### Parameters Reference

- **`<text>`**: any text, 1–500 characters.
- **`<number>`**: a positive integer - the quote number within the current chat. You can find it using `/цитата список`.
- **`<date>`**: any text, 1–64 characters. By default, it is the date of the original message in `DD-MM-YYYY HH:MM`
  format.
- **`<time_zone>`**: an IANA zone name in English (`Region/City`, `UTC`, `Etc/GMT+5`, ...).
- **`<time>`**: time in `HH:MM` format (`00:00`–`23:59`).
- **`<on/off>`**: enable - `1`, `on`, `enabled`, `вкл`, `включить`; disable - `0`, `off`, `disabled`, `выкл`,
  `выключить`.

## Testing

* Bot for testing:
    * Name: "Цитатник"
    * Username: [@tg_quoter_bot](https://t.me/tg_quoter_bot)
* Group for testing:
    * [Развлечения и болталка](https://t.me/+5rIESivktjNhYjVi)
