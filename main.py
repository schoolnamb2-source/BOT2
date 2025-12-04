import discord
from discord import app_commands
import datetime
import os  # <--- ДОДАЙТЕ ЦЕ

# --- СЕКЦІЯ 1: ІНІЦІАЛІЗАЦІЯ КЛІЄНТА ТА НАЛАШТУВАННЯ ---

# Встановлення необхідних прав (Intents)
intents = discord.Intents.default()
intents.members = True 
intents.message_content = True 

class FlashBot(discord.Client):
    def __init__(self, *, intents: discord.Intents):
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)

    async def on_ready(self):
        print(f'Бот {self.user} готовий і працює! (Спалах)')
        try:
            await self.tree.sync()
            print('Слеш-команди синхронізовано.')
        except Exception as e:
            print(f"Помилка синхронізації команд: {e}")

client = FlashBot(intents=intents)

# --- СЕКЦІЯ 2: КОМАНДИ МОДЕРАЦІЇ ---

# 1. БАН - /ban (Перманентний бан)
@client.tree.command(name="ban", description="Банить учасника назавжди.")
@app_commands.describe(member="Учасник, якого потрібно забанити.", reason="Причина бану.")
@app_commands.checks.has_permissions(ban_members=True)
async def ban_command(interaction: discord.Interaction, member: discord.Member, reason: str = "Не вказана"):
    if member.id == interaction.user.id:
        return await interaction.response.send_message("❌ Ви не можете забанити самого себе.", ephemeral=True)
    if interaction.user.top_role <= member.top_role and interaction.guild.owner_id != interaction.user.id:
        return await interaction.response.send_message("❌ Ви не можете забанити учасника з такою ж або вищою роллю.", ephemeral=True)

    try:
        await member.ban(reason=f"Забанено {interaction.user.display_name}. Причина: {reason}")
        await interaction.response.send_message(f"✅ Учасника **{member.display_name}** успішно забанено. Причина: `{reason}`")
    except discord.Forbidden:
        await interaction.response.send_message("❌ У мене немає дозволів на бан цього учасника. Моя роль має бути вищою за роль учасника.", ephemeral=True)


# 2. ВИДАТИ МУТ (ТАЙМ-АУТ) - /timeout
@client.tree.command(name="timeout", description="Обмежує учасника на певний час (Мут).")
@app_commands.describe(member="Учасник, якому встановлюємо тайм-аут.", minutes="Кількість хвилин тайм-ауту.", reason="Причина тайм-ауту.")
@app_commands.checks.has_permissions(moderate_members=True)
async def timeout_command(interaction: discord.Interaction, member: discord.Member, minutes: int, reason: str = "Не вказана"):
    if minutes > 40320: 
        return await interaction.response.send_message("❌ Максимальний тайм-аут – 28 днів (40320 хвилин).", ephemeral=True)
    if member.id == interaction.user.id:
        return await interaction.response.send_message("❌ Ви не можете встановити тайм-аут самому собі.", ephemeral=True)
    if interaction.user.top_role <= member.top_role and interaction.guild.owner_id != interaction.user.id:
        return await interaction.response.send_message("❌ Ви не можете обмежити учасника з такою ж або вищою роллю.", ephemeral=True)

    try:
        duration = datetime.timedelta(minutes=minutes)
        await member.timeout(duration, reason=f"Тайм-аут встановлено {interaction.user.display_name}. Причина: {reason}")
        await interaction.response.send_message(f"⏳ Учаснику **{member.display_name}** встановлено тайм-аут на **{minutes} хв**. Причина: `{reason}`")
    except discord.Forbidden:
        await interaction.response.send_message("❌ У мене немає дозволів на тайм-аут цього учасника. Моя роль має бути вищою.", ephemeral=True)


# 3. ПРИБРАТИ МУТ - /unmute
@client.tree.command(name="unmute", description="Прибрати тайм-аут (мут) у учасника.")
@app_commands.describe(member="Учасник, з якого знімаємо тайм-аут.")
@app_commands.checks.has_permissions(moderate_members=True)
async def unmute_command(interaction: discord.Interaction, member: discord.Member):
    if not member.timed_out:
        return await interaction.response.send_message(f"❌ **{member.display_name}** не має активного тайм-ауту.", ephemeral=True)

    try:
        await member.timeout(None, reason=f"Тайм-аут знято {interaction.user.display_name}")
        await interaction.response.send_message(f"🎉 Тайм-аут (мут) успішно знято з **{member.display_name}**.")
    except discord.Forbidden:
        await interaction.response.send_message("❌ У мене немає дозволів на зняття тайм-ауту.", ephemeral=True)


# 4. ЗМІНА НІКУ - /setnick
@client.tree.command(name="setnick", description="Змінює нікнейм учасника.")
@app_commands.describe(member="Учасник, чий нік змінюємо.", nickname="Новий нікнейм.")
@app_commands.checks.has_permissions(manage_nicknames=True)
async def setnick_command(interaction: discord.Interaction, member: discord.Member, nickname: str):
    if interaction.user.top_role <= member.top_role and interaction.guild.owner_id != interaction.user.id:
        return await interaction.response.send_message("❌ Ви не можете змінити нік учасника з такою ж або вищою роллю.", ephemeral=True)
    
    if len(nickname) > 32:
        return await interaction.response.send_message("❌ Нікнейм не може перевищувати 32 символи.", ephemeral=True)

    try:
        old_nick = member.display_name
        await member.edit(nick=nickname)
        await interaction.response.send_message(f"✏️ Нікнейм **{old_nick}** змінено на **{nickname}**.")
    except discord.Forbidden:
        await interaction.response.send_message("❌ У мене немає дозволів на зміну ніку. Моя роль має бути вищою.", ephemeral=True)


# 5. ГРУПА КОМАНД ДЛЯ РОЛЕЙ (/role add/remove)
role_group = app_commands.Group(name="role", description="Команди для керування ролями учасників.")

@role_group.command(name="add", description="Видати роль учаснику.")
@app_commands.describe(member="Учасник, якому видаємо роль.", role="Роль, яку потрібно видати.")
@app_commands.checks.has_permissions(manage_roles=True)
async def role_add(interaction: discord.Interaction, member: discord.Member, role: discord.Role):
    if role >= interaction.user.top_role and interaction.guild.owner_id != interaction.user.id:
        return await interaction.response.send_message("❌ Ви не можете видати роль, яка є такою ж або вищою за вашу.", ephemeral=True)

    try:
        await member.add_roles(role, reason=f"Роль видав {interaction.user.display_name}")
        await interaction.response.send_message(f"➕ Роль **{role.name}** успішно видана учаснику **{member.display_name}**.", ephemeral=True)
    except discord.Forbidden:
        await interaction.response.send_message("❌ У мене немає дозволів на керування ролями або роль вища за мою.", ephemeral=True)

@role_group.command(name="remove", description="Видалити роль учасника.")
@app_commands.describe(member="Учасник, у якого забираємо роль.", role="Роль, яку потрібно забрати.")
@app_commands.checks.has_permissions(manage_roles=True)
async def role_remove(interaction: discord.Interaction, member: discord.Member, role: discord.Role):
    if role >= interaction.user.top_role and interaction.guild.owner_id != interaction.user.id:
        return await interaction.response.send_message("❌ Ви не можете видалити роль, яка є такою ж або вищою за вашу.", ephemeral=True)

    try:
        await member.remove_roles(role, reason=f"Роль забрав {interaction.user.display_name}")
        await interaction.response.send_message(f"➖ Роль **{role.name}** успішно видалена у учасника **{member.display_name}**.", ephemeral=True)
    except discord.Forbidden:
        await interaction.response.send_message("❌ У мене немає дозволів на керування ролями або роль вища за мою.", ephemeral=True)

client.tree.add_command(role_group)

# --- СЕКЦІЯ 3: ЗАПУСК БОТА ---

# ЗАМІНІТЬ ЦЕЙ РЯДОК НА ВАШ ТОКЕН
from keepalive import keep_alive
keep_alive()

client.run(os.environ['DISCORD_TOKEN'])
