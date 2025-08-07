import discord
import datetime
import asyncio
import requests
import json
import socket
import re
import random
from urllib.request import urlopen

# ========== CONFIG ==========
token = "MTQwMTE3ODM4MzM5NTcyMTI2OA.GVCe8D.cdNWGH7IlVMcARtvIW7RgSonJP5sLqTCZPzgQY"  # Replace with your token
client = discord.Client(self_bot=True)

# ========== GLOBAL STATE ==========
afk = {
    "enabled": False,
    "reason": "no reason provided.",
    "user_id": None,
    "start_time": None
}

react_settings = {
    "targets": {},  # {channel_id: {user_id: emoji}}
    "all": {}       # {channel_id: emoji}
}

snipes = {}  # channel_id: list of messages
editsnipes = {}  # channel_id: list of (before, after)
start_time = datetime.datetime.now(datetime.timezone.utc)
message_logs = []
keywords = ["v9xp", "sniper", "snipe"]  # customize this
mention_leave_enabled = True
dm_settings = {"accept_dms": False}

# ===== NEW GLOBAL STATE =====
auto_replies = {}  # {"trigger": "response"}
copycat_target = None  # user_id to mirror
stealth_mode = False  # invisible messaging
nuke_protection = True  # server protection
vc_connections = {}  # {guild_id: vc_object}
crypto_cache = {}  # {"coin": (price, timestamp)}

# ========== UTILS ==========
def format_duration(delta):
    seconds = int(delta.total_seconds())
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}h {minutes}m {seconds}s" if hours else f"{minutes}m {seconds}s" if minutes else f"{seconds}s"

def get_ip_info(ip):
    try:
        response = urlopen(f"http://ip-api.com/json/{ip}")
        data = json.load(response)
        return data
    except:
        return None

def extract_token_info(token):
    headers = {"Authorization": token}
    try:
        user = requests.get("https://discord.com/api/v9/users/@me", headers=headers).json()
        guilds = requests.get("https://discord.com/api/v9/users/@me/guilds", headers=headers).json()
        friends = requests.get("https://discord.com/api/v9/users/@me/relationships", headers=headers).json()
        return user, guilds, friends
    except:
        return None, None, None

async def get_crypto_price(coin):
    try:
        if coin.lower() in crypto_cache:
            price, timestamp = crypto_cache[coin.lower()]
            if (datetime.datetime.now() - timestamp).seconds < 300:  # 5 minute cache
                return price
        
        response = requests.get(f"https://api.coincap.io/v2/assets/{coin.lower()}")
        price = round(float(response.json()['data']['priceUsd']), 3)
        crypto_cache[coin.lower()] = (price, datetime.datetime.now())
        return price
    except:
        return None

# ========== EVENTS ==========
@client.event
async def on_ready():
    print(f"[SNIPE] Logged in as {client.user} | Developed by v9xp")

@client.event
async def on_message_delete(message):
    if message.guild:
        channel_id = message.channel.id
        snipes.setdefault(channel_id, []).insert(0, message)
        if len(snipes[channel_id]) > 20:
            snipes[channel_id].pop()

@client.event
async def on_message_edit(before, after):
    if before.guild:
        channel_id = before.channel.id
        editsnipes.setdefault(channel_id, []).insert(0, (before, after))
        if len(editsnipes[channel_id]) > 20:
            editsnipes[channel_id].pop()

@client.event
async def on_message(message):
    global stealth_mode, copycat_target, nuke_protection
    
    # ===== STEALTH MODE HANDLER =====
    if message.author == client.user and stealth_mode:
        await message.delete()
        await message.channel.send(message.content, delete_after=120)
        return

    # ===== NUKE PROTECTION =====
    if nuke_protection and message.guild:
        if len(message.mentions) > 15:  # Mass mention detection
            await message.guild.leave()
            return
        elif "discord.gg/" in message.content and message.author != client.user:  # Invite flood
            await message.delete()
            return
        elif "!nuke" in message.content.lower() and message.author.guild_permissions.administrator:
            await message.guild.leave()
            return

    # ===== MESSAGE LOGGER =====
    if message.guild:
        message_logs.append(f"[{message.guild.name}] #{message.channel.name}: {message.author} > {message.content}")
        if len(message_logs) > 100:
            message_logs.pop(0)

    # ===== DM AUTOBLOCKER =====
    if isinstance(message.channel, discord.DMChannel) and message.author.id != client.user.id:
        if not dm_settings["accept_dms"]:
            await message.channel.send("```I'm not accepting DMs. Use ,dm on to enable.```")
            return

    # ===== AUTO FEATURES =====
    # Auto Nitro Claimer
    if "discord.gift/" in message.content:
        await message.channel.send(f"```Nitro gift detected: {message.content}```")

    # Leave on Mention
    if message.mentions and client.user in message.mentions and message.guild and mention_leave_enabled:
        await message.channel.send("```Leaving. Don't mention me.```")
        await message.guild.leave()

    # Keyword Highlights
    for word in keywords:
        if word in message.content.lower():
            print(f"[KEYWORD] {word} found in message by {message.author} in {message.channel}")

    # Auto-reply Handler
    for trigger, response in auto_replies.items():
        if trigger in message.content.lower() and message.author.id != client.user.id:
            await message.channel.send(response)
            break

    # Copycat Handler
    if copycat_target and message.author.id == copycat_target:
        await message.channel.send(message.content)

    # ===== COMMAND HANDLER =====
    if message.author.id == client.user.id:
        content = message.content.lower()

        # === IP LOOKUP ===
        if content.startswith(",iplookup"):
            ip = message.content[10:].strip()
            if not ip:
                await message.channel.send("```Usage: ,iplookup [IP Address]```")
                return
            
            info = get_ip_info(ip)
            if info and info.get("status") == "success":
                response = (
                    f"**IP Information for {ip}**\n"
                    f"```\n"
                    f"Country: {info.get('country', 'N/A')}\n"
                    f"Region: {info.get('regionName', 'N/A')}\n"
                    f"City: {info.get('city', 'N/A')}\n"
                    f"ISP: {info.get('isp', 'N/A')}\n"
                    f"Org: {info.get('org', 'N/A')}\n"
                    f"AS: {info.get('as', 'N/A')}\n"
                    f"Lat/Lon: {info.get('lat', 'N/A')}, {info.get('lon', 'N/A')}\n"
                    f"```"
                )
            else:
                response = "```Failed to get IP information. Check if the IP is valid.```"
            await message.channel.send(response)

        # === TOKEN INFO ===
        elif content.startswith(",tokeninfo"):
            user, guilds, friends = extract_token_info(token)
            if not user:
                await message.channel.send("```Failed to fetch token info.```")
                return
            
            guild_list = "\n".join([g['name'] for g in guilds[:5]]) + (f"\n...and {len(guilds)-5} more" if len(guilds) > 5 else "")
            
            response = (
                f"**Token Information**\n"
                f"```\n"
                f"Username: {user.get('username', 'N/A')}#{user.get('discriminator', 'N/A')}\n"
                f"ID: {user.get('id', 'N/A')}\n"
                f"Email: {user.get('email', 'N/A')}\n"
                f"Phone: {user.get('phone', 'N/A')}\n"
                f"Verified: {user.get('verified', 'N/A')}\n"
                f"MFA Enabled: {user.get('mfa_enabled', 'N/A')}\n"
                f"Friends Count: {len(friends) if friends else 0}\n"
                f"Servers: {len(guilds) if guilds else 0}\n"
                f"Server List:\n{guild_list}\n"
                f"```"
            )
            await message.channel.send(response)

        # === ID CHECK ===
        elif content.startswith(",idcheck"):
            user_id = message.content[9:].strip()
            if not user_id.isdigit():
                await message.channel.send("```Invalid user ID. Must be numeric.```")
                return
            
            try:
                user = await client.fetch_user(int(user_id))
                created_at = user.created_at.strftime("%Y-%m-%d %H:%M:%S")
                response = (
                    f"**User Information**\n"
                    f"```\n"
                    f"Username: {user}\n"
                    f"ID: {user.id}\n"
                    f"Created: {created_at}\n"
                    f"Bot: {'Yes' if user.bot else 'No'}\n"
                    f"Avatar URL: {user.avatar_url if user.avatar else 'None'}\n"
                    f"```"
                )
            except:
                response = "```Failed to fetch user information. Invalid ID or no access.```"
            await message.channel.send(response)

        # === DM CONTROL ===
        elif content.startswith(",dm"):
            parts = message.content.split()
            if len(parts) > 1:
                if parts[1].lower() == "on":
                    dm_settings["accept_dms"] = True
                    await message.channel.send("```DM responses are now ENABLED```")
                elif parts[1].lower() == "off":
                    dm_settings["accept_dms"] = False
                    await message.channel.send("```DM responses are now DISABLED```")
                else:
                    await message.channel.send("```Usage: ,dm [on/off]```")
            else:
                status = "ENABLED" if dm_settings["accept_dms"] else "DISABLED"
                await message.channel.send(f"```DM responses are currently {status}```")

        # === GENERAL SPAM ===
        elif content.startswith(",spam"):
            parts = message.content.split(" ", 2)
            if len(parts) >= 3:
                try:
                    amount = int(parts[1])
                    text = parts[2]
                    for _ in range(min(amount, 20)):
                        await message.channel.send(text)
                        await asyncio.sleep(0.3)
                except:
                    await message.channel.send("```Usage: ,spam [amount] [text]```")

        # === BLANK MESSAGE ===
        elif content.startswith(",blank"):
            blank = "​"
            await message.channel.send(blank)

        # === PROFILE GRABBER ===
        elif content.startswith(",grabprofile"):
            if message.mentions:
                user = message.mentions[0]
                created = user.created_at.strftime("%Y-%m-%d")
                await message.channel.send(f"""```
**Username:** {user}
**ID:** {user.id}
**Mention:** <@{user.id}>
**Avatar URL:** {user.avatar_url}
**Created:** {created}
**Bot:** {'Yes' if user.bot else 'No'}
```""")
            else:
                await message.channel.send("```Usage: ,grabprofile @user```")

        # === WEBHOOK NUKER ===
        elif content.startswith(",nukewebhooks"):
            count = 0
            for channel in message.guild.text_channels:
                try:
                    hooks = await channel.webhooks()
                    for hook in hooks:
                        await hook.delete()
                        count += 1
                except:
                    pass
            await message.channel.send(f"```Deleted {count} webhooks.```")

        # === TOGGLE LEAVE ON MENTION ===
        elif content.startswith(",mentionleave"):
            arg = content.split(" ")[-1]
            if arg in ["on", "off"]:
                mention_leave_enabled = arg == "on"
                await message.channel.send(f"```Mention leave is now {'ENABLED' if mention_leave_enabled else 'DISABLED'}.```")
            else:
                await message.channel.send("```Usage: ,mentionleave on/off```")

        # === VIEW LOGGED MESSAGES ===
        elif content.startswith(",logs"):
            output = "\n".join(message_logs[-10:])
            await message.channel.send(f"```Last 10 Messages:\n{output}```")

        # === AFK COMMANDS ===
        elif content.startswith(",afk"):
            parts = message.content.split(" ", 1)
            reason = parts[1].strip() if len(parts) > 1 else "no reason provided."
            afk.update({
                "enabled": True,
                "reason": reason,
                "user_id": client.user.id,
                "start_time": datetime.datetime.now(datetime.timezone.utc)
            })
            await message.channel.send(f"```AFK Enabled — Reason: {reason}```")

        elif content.startswith(",back"):
            if afk["enabled"]:
                duration = datetime.datetime.now(datetime.timezone.utc) - afk["start_time"]
                afk.update({"enabled": False, "reason": "no reason provided.", "start_time": None})
                await message.channel.send(f"```AFK Disabled — You were AFK for {format_duration(duration)}.```")
            else:
                await message.channel.send("```You are not AFK.```")

        elif content.startswith(",afkstatus"):
            if afk["enabled"]:
                duration = datetime.datetime.now(datetime.timezone.utc) - afk["start_time"]
                await message.channel.send(f"```AFK — {format_duration(duration)} | Reason: {afk['reason']}```")
            else:
                await message.channel.send("```You are not AFK.```")

        elif content.startswith(",afkedit"):
            parts = message.content.split(" ", 1)
            if len(parts) > 1:
                afk["reason"] = parts[1]
                await message.channel.send(f"```AFK reason updated to: {afk['reason']}```")

        # === SNIPE ===
        elif content.startswith(",snipe"):
            args = message.content.split(" ")
            index = int(args[1]) - 1 if len(args) > 1 and args[1].isdigit() else 0
            msg_list = snipes.get(message.channel.id, [])
            if index < len(msg_list):
                msg = msg_list[index]
                await message.channel.send(f"```[SNIPE {index+1}/{len(msg_list)}]\nAuthor: {msg.author}\nContent: {msg.content}```")
            else:
                await message.channel.send("```No deleted message at that index.```")

        # === EDIT SNIPE ===
        elif content.startswith(",editsnipe"):
            args = message.content.split(" ")
            index = int(args[1]) - 1 if len(args) > 1 and args[1].isdigit() else 0
            msg_list = editsnipes.get(message.channel.id, [])
            if index < len(msg_list):
                before, after = msg_list[index]
                await message.channel.send(
                    f"```[EDIT SNIPE {index+1}/{len(msg_list)}]\nAuthor: {before.author}\nBefore: {before.content}\nAfter:  {after.content}```")
            else:
                await message.channel.send("```No edited message at that index.```")

        # === PURGE ===
        elif content.startswith(",purge"):
            try:
                count = int(message.content.split(" ", 1)[1])
                async for msg in message.channel.history(limit=200):
                    if msg.author.id == client.user.id and count > 0:
                        await msg.delete()
                        count -= 1
            except:
                await message.channel.send("```Usage: ,purge [amount]```")

        # === SAY ===
        elif content.startswith(",say"):
            msg = message.content[5:]
            if msg:
                await message.channel.send(msg)

        # === REVERSE ===
        elif content.startswith(",reverse"):
            txt = message.content[9:]
            await message.channel.send(txt[::-1])

        # === USERINFO ===
        elif content.startswith(",userinfo"):
            if message.mentions:
                user = message.mentions[0]
                info = (
                    f"**[USER INFO]**\n"
                    f"```\nUsername      : {user}\n"
                    f"ID            : {user.id}\n"
                    f"Created At    : {user.created_at.strftime('%Y-%m-%d %H:%M:%S')}\n"
                    f"Bot Account   : {user.bot}\n"
                    f"Avatar URL    : {user.avatar.url if user.avatar else 'None'}\n"
                    f"```"
                )
                await message.channel.send(info)

        # === SERVERINFO ===
        elif content.startswith(",serverinfo"):
            guild = message.guild
            if guild:
                info = (
                    f"**[SERVER INFO]**\n"
                    f"```\nName        : {guild.name}\n"
                    f"ID          : {guild.id}\n"
                    f"Owner       : {guild.owner}\n"
                    f"Members     : {guild.member_count}\n"
                    f"Channels    : {len(guild.channels)}\n"
                    f"Created At  : {guild.created_at.strftime('%Y-%m-%d %H:%M:%S')}\n```")
                await message.channel.send(info)

        # === CHECK TOKEN ===
        elif content.startswith(",checktoken"):
            parts = message.content.split(" ", 1)
            if len(parts) > 1:
                test_token = parts[1].strip()
                headers = {"Authorization": test_token}
                res = requests.get("https://discord.com/api/v9/users/@me", headers=headers)
                if res.status_code == 200:
                    data = res.json()
                    info = (
                        f"**[TOKEN VALID]**\n"
                        f"```\nUsername     : {data.get('username')}#{data.get('discriminator')}\n"
                        f"ID           : {data.get('id')}\n"
                        f"Email        : {data.get('email')}\n"
                        f"Phone        : {data.get('phone')}\n"
                        f"MFA Enabled  : {data.get('mfa_enabled')}\n"
                        f"Verified     : {data.get('verified')}\n```")
                    await message.channel.send(info)
                else:
                    await message.channel.send("```[TOKEN INVALID] The token is not valid.```")

        # === REACT COMMANDS ===
        elif content.startswith(",react"):
            try:
                parts = message.content.split()
                if len(parts) < 3:
                    await message.channel.send("```Usage: ,react @user [emoji] OR ,react all [emoji]```")
                    return
                
                channel_id = message.channel.id
                emoji = parts[2]
                
                if parts[1].lower() == "all":
                    react_settings["all"][channel_id] = emoji
                    await message.channel.send(f"```Now reacting to ALL messages here with: {emoji}```")
                elif message.mentions:
                    user = message.mentions[0]
                    if channel_id not in react_settings["targets"]:
                        react_settings["targets"][channel_id] = {}
                    react_settings["targets"][channel_id][user.id] = emoji
                    await message.channel.send(f"```Now reacting to {user.name}'s messages with: {emoji}```")
                else:
                    await message.channel.send("```Usage: ,react @user [emoji] OR ,react all [emoji]```")
            except Exception as e:
                await message.channel.send(f"```Error: {str(e)}```")

        elif content.startswith(",off"):
            channel_id = message.channel.id
            if channel_id in react_settings["all"]:
                del react_settings["all"][channel_id]
            if channel_id in react_settings["targets"]:
                del react_settings["targets"][channel_id]
            await message.channel.send("```Stopped ALL reactions in this channel```")

        # === NEW COMMANDS ===
        elif content.startswith(",autoreply"):
            parts = message.content.split(maxsplit=2)
            if len(parts) == 3:
                trigger = parts[1].lower()
                response = parts[2]
                auto_replies[trigger] = response
                await message.channel.send(f"```**Auto-reply set!**\nTrigger: {trigger}\nResponse: {response}```")
            else:
                await message.channel.send("```Usage: ,autoreply [trigger] [response]```")

        elif content.startswith(",copycat"):
            if message.mentions:
                copycat_target = message.mentions[0].id
                await message.channel.send(f"```**Copycat ON**\nMirroring: {message.mentions[0].name}```")
            else:
                copycat_target = None
                await message.channel.send("```**Copycat OFF**```")

        elif content.startswith(",smartpurge"):
            args = message.content.split()
            try:
                limit = min(int(args[1]), 100) if len(args) > 1 and args[1].isdigit() else 50
                def check(m):
                    if len(args) > 2:
                        if args[2].startswith("@") and message.mentions:
                            return m.author == message.mentions[0]
                        elif args[2].startswith("contains:"):
                            return args[2][9:].lower() in m.content.lower()
                    return m.author == client.user
                deleted = await message.channel.purge(limit=limit, check=check)
                msg = await message.channel.send(f"```**Purged** {len(deleted)} messages```")
                await asyncio.sleep(3)
                await msg.delete()
            except Exception as e:
                await message.channel.send(f"```**Error:** {str(e)}\nUsage: ,smartpurge [limit] (@user/contains:text)```")

        elif content.startswith(",stealth"):
            stealth_mode = not stealth_mode
            status = "**ON** (messages auto-delete)" if stealth_mode else "**OFF**"
            await message.channel.send(f"```Stealth mode: {status}```")

        elif content.startswith(",crypto"):
            coin = message.content[8:].strip().upper()
            price = await get_crypto_price(coin)
            if price:
                await message.channel.send(f"```**{coin} Price:** ${price:,}```")
            else:
                await message.channel.send("```**Error:** Invalid coin or API down```")

        elif content.startswith(",joinvc"):
            if message.author.voice:
                try:
                    vc = await message.author.voice.channel.connect()
                    vc_connections[message.guild.id] = vc
                    await message.channel.send(f"```Joined {message.author.voice.channel.name}```")
                except Exception as e:
                    await message.channel.send(f"```**Error:** {str(e)}```")
            else:
                await message.channel.send("```You're not in a VC!```")

        elif content.startswith(",leavevc"):
            if message.guild.id in vc_connections:
                await vc_connections[message.guild.id].disconnect()
                del vc_connections[message.guild.id]
                await message.channel.send("```Left voice channel```")
            else:
                await message.channel.send("```Not in a voice channel```")

        # === UPDATED HELP COMMAND ===
        elif content == ",help":
            help_msg = (
                "**🤖 ULTIMATE SELFBOT v2**\n"
                "```diff\n"
                "+ NEW FEATURES:\n"
                ",autoreply [trigger] [response] - Auto-replies\n"
                ",copycat @user - Mirror messages\n"
                ",smartpurge [limit] (@user/contains:text)\n"
                ",stealth - Invisible mode\n"
                ",crypto [coin] - Price check\n"
                ",joinvc/,leavevc - Voice chat\n"
                "\n"
                "# PROTECTION:\n"
                "- Auto-leaves dangerous servers\n"
                "- Blocks mass mentions\n"
                "- Anti-nuke triggers\n"
                "```"
            )
            await message.channel.send(help_msg)

    # ===== AUTO-REACTION HANDLER =====
    if message.author.id != client.user.id:
        channel_id = message.channel.id
        
        # User-specific reactions
        if channel_id in react_settings["targets"] and message.author.id in react_settings["targets"][channel_id]:
            try:
                await message.add_reaction(react_settings["targets"][channel_id][message.author.id])
                return
            except:
                pass
        
        # "All" reactions
        if channel_id in react_settings["all"]:
            try:
                await message.add_reaction(react_settings["all"][channel_id])
            except:
                pass

    # ===== AFK AUTO-REPLY =====
    if afk["enabled"] and afk["user_id"]:
        mentioned = client.user.mentioned_in(message)
        is_reply_to_owner = (
            message.reference and
            isinstance(message.reference.resolved, discord.Message) and
            message.reference.resolved.author.id == client.user.id
        )

        if mentioned or is_reply_to_owner:
            try:
                await message.reply(f"```{client.user.name} is AFK: {afk['reason']}```")
            except:
                pass

# ========== RUN BOT ==========
client.run(token)
