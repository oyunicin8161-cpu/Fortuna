# -*- coding: utf-8 -*-
# BUVE Bot — İŞE YARAR odaklı: Karşılama, Otorol, Ticket, Otomod, Log, Özel komut,
# Tepki-rol, Moderasyon, Ekonomi, Seviye, Bilgi, Araçlar.
import discord, asyncio, random, os, json, time, datetime, re
from discord.ext import commands

TOKEN = open("token.txt", encoding="utf-8").read().strip() if os.path.exists("token.txt") else ""
RENK = 0x19d3ff
VERI_DOSYA = "veri.json"

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)

# ---------------- VERİ ----------------
def veri_oku():
    try: return json.load(open(VERI_DOSYA, encoding="utf-8"))
    except Exception: return {}
def veri_yaz(d):
    try: json.dump(d, open(VERI_DOSYA, "w", encoding="utf-8"), ensure_ascii=False)
    except Exception: pass
VERI = veri_oku()
for k in ("ekonomi", "seviye", "gunluk", "calis", "uyari", "ayar", "ozel", "rolmesaj"):
    VERI.setdefault(k, {})

def ayar(gid):
    return VERI["ayar"].setdefault(str(gid), {})
def bakiye_al(k): return VERI["ekonomi"].get(k, 0)
def bakiye_ekle(k, m): VERI["ekonomi"][k] = max(0, bakiye_al(k) + m); veri_yaz(VERI)


@bot.event
async def on_ready():
    print(f"[+] {bot.user} aktif! {len(bot.guilds)} sunucu, {len(bot.commands)} komut.")
    try: await bot.change_presence(activity=discord.Game(f"!yardım • {len(bot.commands)} komut"))
    except Exception: pass


# ========== OLAYLAR ==========
@bot.event
async def on_member_join(member):
    a = ayar(member.guild.id)
    # Karşılama
    try:
        kid = a.get("karsilama_kanal")
        if kid:
            kanal = member.guild.get_channel(kid)
            msj = a.get("karsilama_mesaj", "Hoş geldin {uye}!").replace("{uye}", member.mention).replace("{sunucu}", member.guild.name)
            if kanal: await kanal.send(msj)
    except Exception: pass
    # Otorol
    try:
        rid = a.get("otorol")
        if rid:
            rol = member.guild.get_role(rid)
            if rol: await member.add_roles(rol)
    except Exception: pass


@bot.event
async def on_message(message):
    if message.author.bot or not message.guild:
        return
    a = ayar(message.guild.id)
    # Otomod: davet / link engelle (yetkili hariç)
    try:
        if a.get("otomod") and not message.author.guild_permissions.manage_messages:
            if re.search(r"(discord\.gg/|discord\.com/invite/|https?://)", message.content, re.I):
                await message.delete()
                u = await message.channel.send(f"⚠️ {message.author.mention}, burada link/davet paylaşılamaz.")
                await asyncio.sleep(4)
                try: await u.delete()
                except Exception: pass
                return
    except Exception: pass
    # XP / seviye
    try:
        k = f"{message.guild.id}:{message.author.id}"
        s = VERI["seviye"].get(k, {"xp": 0, "sondk": 0, "sv": 0})
        if time.time() - s.get("sondk", 0) > 60:
            s["xp"] += random.randint(5, 12); s["sondk"] = time.time()
            eski = s.get("sv", 0); yeni = int((s["xp"] / 100) ** 0.5); s["sv"] = yeni
            VERI["seviye"][k] = s; veri_yaz(VERI)
            if yeni > eski and yeni > 0:
                await message.channel.send(f"🎉 {message.author.mention} **seviye {yeni}** oldu!")
    except Exception: pass
    # Özel komutlar (sahibin tanımladığı)
    try:
        oz = VERI["ozel"].get(str(message.guild.id), {})
        if message.content.startswith("!"):
            isim = message.content[1:].split(" ")[0].lower()
            if isim in oz:
                await message.channel.send(oz[isim]); return
    except Exception: pass
    await bot.process_commands(message)


@bot.event
async def on_message_delete(message):
    if message.author.bot or not message.guild:
        return
    a = ayar(message.guild.id)
    lid = a.get("log_kanal")
    if lid:
        kanal = message.guild.get_channel(lid)
        if kanal:
            e = discord.Embed(title="🗑️ Mesaj silindi", color=0xff5c5c,
                              description=f"**Kanal:** {message.channel.mention}\n**Kişi:** {message.author}\n**Mesaj:** {message.content[:500]}")
            try: await kanal.send(embed=e)
            except Exception: pass


@bot.event
async def on_raw_reaction_add(payload):
    await _rol_tepki(payload, True)
@bot.event
async def on_raw_reaction_remove(payload):
    await _rol_tepki(payload, False)
async def _rol_tepki(payload, ekle):
    try:
        harita = VERI["rolmesaj"].get(str(payload.message_id))
        if not harita: return
        rid = harita.get(str(payload.emoji))
        if not rid: return
        g = bot.get_guild(payload.guild_id)
        if not g: return
        uye = g.get_member(payload.user_id)
        rol = g.get_role(rid)
        if not uye or uye.bot or not rol: return
        if ekle: await uye.add_roles(rol)
        else: await uye.remove_roles(rol)
    except Exception: pass


# ========== GENEL ==========
@bot.command()
async def ping(ctx): await ctx.send(f"🏓 Pong! {round(bot.latency*1000)} ms")

@bot.command(name="komutlar")
async def komutlar(ctx): await ctx.send(f"📋 **{len(bot.commands)}** komutum var! `!yardım`")

@bot.command(name="botbilgi", aliases=["bot"])
async def botbilgi(ctx):
    e = discord.Embed(title="🤖 Bot", color=RENK)
    e.add_field(name="Sunucu", value=str(len(bot.guilds)))
    e.add_field(name="Komut", value=str(len(bot.commands)))
    e.add_field(name="Gecikme", value=f"{round(bot.latency*1000)} ms")
    await ctx.send(embed=e)

@bot.command(name="yardım", aliases=["yardim", "komut"])
async def yardim(ctx):
    e = discord.Embed(title="📋 BUVE Bot", description=f"{len(bot.commands)} komut", color=RENK)
    e.add_field(name="⚙️ Kurulum (sahip)", value="karşılamaayarla, karşılamakapat, otorol, otorolkapat, logayarla, logkapat, otomod, özelkomut, rolmesaj", inline=False)
    e.add_field(name="🎫 Destek", value="ticket, kapat", inline=False)
    e.add_field(name="🛡️ Moderasyon", value="temizle, at, yasakla, yasakkaldır, sustur, susturkaldır, uyar, uyarılar, uyarısil, yavaşmod, kilitle, kilitaç, rolver, rolal", inline=False)
    e.add_field(name="🎉 Çekiliş", value="çekiliş, yeniden", inline=False)
    e.add_field(name="💰 Ekonomi", value="bakiye, günlük, çalış, ver, zenginler", inline=False)
    e.add_field(name="⭐ Seviye", value="seviye, sıralama", inline=False)
    e.add_field(name="ℹ️ Bilgi", value="sunucu, kullanıcı, avatar, üyesayısı", inline=False)
    e.add_field(name="🧰 Araçlar", value="anket, hatırlat, hesapla, seç, duyuru, embed, sayaç", inline=False)
    await ctx.send(embed=e)


# ========== KURULUM (işe yarar çekirdek) ==========
@bot.command(name="karşılamaayarla", aliases=["karsilamaayarla"])
@commands.has_permissions(manage_guild=True)
async def karsilamaayarla(ctx, kanal: discord.TextChannel, *, mesaj: str):
    a = ayar(ctx.guild.id); a["karsilama_kanal"] = kanal.id; a["karsilama_mesaj"] = mesaj; veri_yaz(VERI)
    await ctx.send(f"✅ Karşılama ayarlandı: {kanal.mention}\nMesaj: {mesaj}\n(İpucu: `{{uye}}` ve `{{sunucu}}` kullanabilirsin.)")

@bot.command(name="karşılamakapat", aliases=["karsilamakapat"])
@commands.has_permissions(manage_guild=True)
async def karsilamakapat(ctx):
    ayar(ctx.guild.id).pop("karsilama_kanal", None); veri_yaz(VERI)
    await ctx.send("✅ Karşılama kapatıldı.")

@bot.command()
@commands.has_permissions(manage_guild=True)
async def otorol(ctx, *, rol: discord.Role):
    ayar(ctx.guild.id)["otorol"] = rol.id; veri_yaz(VERI)
    await ctx.send(f"✅ Yeni üyelere otomatik **{rol.name}** rolü verilecek.")

@bot.command(name="otorolkapat")
@commands.has_permissions(manage_guild=True)
async def otorolkapat(ctx):
    ayar(ctx.guild.id).pop("otorol", None); veri_yaz(VERI)
    await ctx.send("✅ Otorol kapatıldı.")

@bot.command(name="logayarla")
@commands.has_permissions(manage_guild=True)
async def logayarla(ctx, kanal: discord.TextChannel):
    ayar(ctx.guild.id)["log_kanal"] = kanal.id; veri_yaz(VERI)
    await ctx.send(f"✅ Silinen mesajlar {kanal.mention} kanalına yazılacak.")

@bot.command(name="logkapat")
@commands.has_permissions(manage_guild=True)
async def logkapat(ctx):
    ayar(ctx.guild.id).pop("log_kanal", None); veri_yaz(VERI)
    await ctx.send("✅ Log kapatıldı.")

@bot.command()
@commands.has_permissions(manage_guild=True)
async def otomod(ctx, durum: str = ""):
    ac = durum.lower() in ("aç", "ac", "on", "açık", "acik")
    ayar(ctx.guild.id)["otomod"] = ac; veri_yaz(VERI)
    await ctx.send(f"🛡️ Otomatik moderasyon (link/davet engelleme) {'AÇILDI' if ac else 'KAPATILDI'}. Kullanım: `!otomod aç` / `!otomod kapat`")

@bot.command(name="özelkomut", aliases=["ozelkomut"])
@commands.has_permissions(manage_guild=True)
async def ozelkomut(ctx, islem: str = "", isim: str = "", *, cevap: str = ""):
    oz = VERI["ozel"].setdefault(str(ctx.guild.id), {})
    if islem == "ekle" and isim and cevap:
        oz[isim.lower()] = cevap; veri_yaz(VERI)
        await ctx.send(f"✅ `!{isim.lower()}` komutu eklendi.")
    elif islem == "sil" and isim:
        oz.pop(isim.lower(), None); veri_yaz(VERI)
        await ctx.send(f"✅ `!{isim.lower()}` silindi.")
    elif islem == "liste":
        await ctx.send("📋 Özel komutlar: " + (", ".join("!" + x for x in oz) if oz else "yok"))
    else:
        await ctx.send("Kullanım:\n`!özelkomut ekle kurallar Sunucu kurallarımız: ...`\n`!özelkomut sil kurallar`\n`!özelkomut liste`")

@bot.command(name="rolmesaj", aliases=["tepkirol"])
@commands.has_permissions(manage_roles=True)
async def rolmesaj(ctx, emoji: str, rol: discord.Role, *, baslik: str = "Rol almak için tepki ver"):
    m = await ctx.send(embed=discord.Embed(title="🎭 Tepki-Rol", description=f"{emoji} → **{rol.name}**\n\n{baslik}", color=RENK))
    await m.add_reaction(emoji)
    VERI["rolmesaj"][str(m.id)] = {emoji: rol.id}; veri_yaz(VERI)
    await ctx.send("✅ Tepki-rol kuruldu. Üyeler emojiye basınca rolü alır.", delete_after=5)


# ========== DESTEK (ticket) ==========
@bot.command()
async def ticket(ctx, *, konu: str = "Destek"):
    ad = f"ticket-{ctx.author.name}".lower()[:90]
    var = discord.utils.get(ctx.guild.channels, name=ad)
    if var:
        await ctx.send(f"⚠️ Zaten açık bir ticketin var: {var.mention}"); return
    ow = {
        ctx.guild.default_role: discord.PermissionOverwrite(view_channel=False),
        ctx.author: discord.PermissionOverwrite(view_channel=True, send_messages=True),
        ctx.guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True),
    }
    try:
        kanal = await ctx.guild.create_text_channel(ad, overwrites=ow)
        await kanal.send(f"🎫 {ctx.author.mention} destek talebin açıldı. Konu: **{konu}**\nYetkililer birazdan yardımcı olacak. Kapatmak için `!kapat`.")
        await ctx.send(f"✅ Ticket açıldı: {kanal.mention}")
    except Exception:
        await ctx.send("⚠️ Ticket açamadım (botun 'Kanal Yönet' yetkisi olmalı).")

@bot.command()
async def kapat(ctx):
    if ctx.channel.name.startswith("ticket-"):
        await ctx.send("🔒 Ticket 5 saniye içinde kapatılıyor...")
        await asyncio.sleep(5)
        try: await ctx.channel.delete()
        except Exception: pass
    else:
        await ctx.send("⚠️ Bu bir ticket kanalı değil.")


# ========== MODERASYON ==========
@bot.command()
@commands.has_permissions(manage_messages=True)
async def temizle(ctx, sayi: int):
    sayi = max(1, min(sayi, 100)); s = await ctx.channel.purge(limit=sayi + 1)
    m = await ctx.send(f"🧹 {len(s)-1} mesaj silindi."); await asyncio.sleep(3)
    try: await m.delete()
    except Exception: pass

@bot.command()
@commands.has_permissions(kick_members=True)
async def at(ctx, uye: discord.Member, *, sebep: str = "Belirtilmedi"):
    await uye.kick(reason=sebep); await ctx.send(f"👢 {uye} atıldı. Sebep: {sebep}")

@bot.command()
@commands.has_permissions(ban_members=True)
async def yasakla(ctx, uye: discord.Member, *, sebep: str = "Belirtilmedi"):
    await uye.ban(reason=sebep); await ctx.send(f"🔨 {uye} yasaklandı. Sebep: {sebep}")

@bot.command(name="yasakkaldır", aliases=["yasakkaldir"])
@commands.has_permissions(ban_members=True)
async def yasakkaldir(ctx, kid: int):
    try:
        u = await bot.fetch_user(kid); await ctx.guild.unban(u); await ctx.send(f"✅ {u} yasağı kaldırıldı.")
    except Exception: await ctx.send("⚠️ Bulamadım.")

@bot.command()
@commands.has_permissions(moderate_members=True)
async def sustur(ctx, uye: discord.Member, dakika: int, *, sebep: str = "Belirtilmedi"):
    await uye.timeout(discord.utils.utcnow() + datetime.timedelta(minutes=max(1, dakika)), reason=sebep)
    await ctx.send(f"🔇 {uye} {dakika} dk susturuldu.")

@bot.command(name="susturkaldır", aliases=["susturkaldir"])
@commands.has_permissions(moderate_members=True)
async def susturkaldir(ctx, uye: discord.Member):
    await uye.timeout(None); await ctx.send(f"🔊 {uye} susturması kaldırıldı.")

@bot.command()
@commands.has_permissions(manage_messages=True)
async def uyar(ctx, uye: discord.Member, *, sebep: str = "Belirtilmedi"):
    k = f"{ctx.guild.id}:{uye.id}"; VERI["uyari"].setdefault(k, []).append(sebep); veri_yaz(VERI)
    await ctx.send(f"⚠️ {uye} uyarıldı. Toplam: {len(VERI['uyari'][k])}")

@bot.command(name="uyarılar", aliases=["uyarilar"])
async def uyarilar(ctx, uye: discord.Member = None):
    uye = uye or ctx.author; k = f"{ctx.guild.id}:{uye.id}"; lst = VERI["uyari"].get(k, [])
    await ctx.send(f"✅ {uye} için uyarı yok." if not lst else f"⚠️ {uye} ({len(lst)}):\n" + "\n".join(f"{i+1}. {s}" for i, s in enumerate(lst)))

@bot.command(name="uyarısil", aliases=["uyarisil"])
@commands.has_permissions(manage_messages=True)
async def uyarisil(ctx, uye: discord.Member):
    VERI["uyari"][f"{ctx.guild.id}:{uye.id}"] = []; veri_yaz(VERI); await ctx.send(f"🧹 {uye} uyarıları silindi.")

@bot.command(name="yavaşmod", aliases=["yavasmod"])
@commands.has_permissions(manage_channels=True)
async def yavasmod(ctx, saniye: int):
    await ctx.channel.edit(slowmode_delay=max(0, min(saniye, 21600)))
    await ctx.send(f"🐢 Yavaş mod {saniye}sn." if saniye else "⚡ Yavaş mod kapalı.")

@bot.command()
@commands.has_permissions(manage_channels=True)
async def kilitle(ctx):
    await ctx.channel.set_permissions(ctx.guild.default_role, send_messages=False); await ctx.send("🔒 Kilitlendi.")

@bot.command(name="kilitaç", aliases=["kilitac"])
@commands.has_permissions(manage_channels=True)
async def kilitac(ctx):
    await ctx.channel.set_permissions(ctx.guild.default_role, send_messages=None); await ctx.send("🔓 Açıldı.")

@bot.command()
@commands.has_permissions(manage_roles=True)
async def rolver(ctx, uye: discord.Member, *, rol: discord.Role):
    await uye.add_roles(rol); await ctx.send(f"🎭 {uye} → {rol.name} verildi.")

@bot.command()
@commands.has_permissions(manage_roles=True)
async def rolal(ctx, uye: discord.Member, *, rol: discord.Role):
    await uye.remove_roles(rol); await ctx.send(f"🎭 {uye} → {rol.name} alındı.")


# ========== ÇEKİLİŞ ==========
@bot.command(name="çekiliş", aliases=["cekilis", "çekilis", "cekiliş"])
@commands.has_permissions(manage_guild=True)
async def cekilis(ctx, dakika: int, kazanan: int, *, odul: str):
    if dakika < 1 or kazanan < 1: await ctx.send("⚠️ En az 1."); return
    m = await ctx.send(embed=discord.Embed(title="🎉 ÇEKİLİŞ 🎉", description=f"**Ödül:** {odul}\n**Kazanan:** {kazanan}\n**Süre:** {dakika} dk\n\n🎉 ile katıl!", color=RENK))
    await m.add_reaction("🎉"); await asyncio.sleep(dakika * 60)
    try: m = await ctx.channel.fetch_message(m.id)
    except Exception: return
    kat = []
    for r in m.reactions:
        if str(r.emoji) == "🎉":
            async for u in r.users():
                if not u.bot: kat.append(u)
    if not kat: await ctx.send("😢 Katılan yok."); return
    kz = random.sample(kat, min(kazanan, len(kat)))
    await ctx.send("🎊 Kazanan: " + ", ".join(k.mention for k in kz) + f" — **{odul}**!")

@bot.command(name="yeniden", aliases=["reroll"])
@commands.has_permissions(manage_guild=True)
async def yeniden(ctx):
    async for m in ctx.channel.history(limit=30):
        for r in m.reactions:
            if str(r.emoji) == "🎉":
                kat = [u async for u in r.users() if not u.bot]
                if kat: await ctx.send(f"🎊 Yeni kazanan: {random.choice(kat).mention}!"); return
    await ctx.send("⚠️ Çekiliş bulamadım.")


# ========== EKONOMİ ==========
@bot.command()
async def bakiye(ctx, uye: discord.Member = None):
    uye = uye or ctx.author; await ctx.send(f"💰 {uye.display_name}: **{bakiye_al(f'{ctx.guild.id}:{uye.id}')}** 🪙")

@bot.command(name="günlük", aliases=["gunluk"])
async def gunluk(ctx):
    k = f"{ctx.guild.id}:{ctx.author.id}"; son = VERI["gunluk"].get(k, 0)
    if time.time() - son < 86400:
        await ctx.send(f"⏳ {int((86400-(time.time()-son))/3600)} saat sonra tekrar gel."); return
    o = random.randint(100, 300); VERI["gunluk"][k] = time.time(); veri_yaz(VERI); bakiye_ekle(k, o)
    await ctx.send(f"🎁 Günlük: **{o}** 🪙!")

@bot.command(name="çalış", aliases=["calis"])
async def calis(ctx):
    k = f"{ctx.guild.id}:{ctx.author.id}"; son = VERI["calis"].get(k, 0)
    if time.time() - son < 3600:
        await ctx.send(f"⏳ {int((3600-(time.time()-son))/60)} dk sonra."); return
    kz = random.randint(20, 80); VERI["calis"][k] = time.time(); veri_yaz(VERI); bakiye_ekle(k, kz)
    await ctx.send(f"💼 Çalıştın, **{kz}** 🪙 kazandın!")

@bot.command()
async def ver(ctx, uye: discord.Member, miktar: int):
    if miktar < 1 or uye.id == ctx.author.id: await ctx.send("⚠️ Geçersiz."); return
    k1 = f"{ctx.guild.id}:{ctx.author.id}"; k2 = f"{ctx.guild.id}:{uye.id}"
    if bakiye_al(k1) < miktar: await ctx.send("⚠️ Paran yok."); return
    bakiye_ekle(k1, -miktar); bakiye_ekle(k2, miktar); await ctx.send(f"💸 {uye.display_name} → {miktar} 🪙 gönderildi.")

@bot.command(name="zenginler", aliases=["zengin"])
async def zenginler(ctx):
    liste = [(k, v) for k, v in VERI["ekonomi"].items() if k.startswith(f"{ctx.guild.id}:") and v > 0]
    liste.sort(key=lambda x: -x[1])
    if not liste: await ctx.send("💰 Para yok."); return
    s = "".join(f"**{i}.** {(ctx.guild.get_member(int(k.split(':')[1])) or k.split(':')[1])} — {v} 🪙\n" for i, (k, v) in enumerate(liste[:10], 1))
    await ctx.send(embed=discord.Embed(title="🏆 En Zenginler", description=s, color=RENK))


# ========== SEVİYE ==========
@bot.command()
async def seviye(ctx, uye: discord.Member = None):
    uye = uye or ctx.author; s = VERI["seviye"].get(f"{ctx.guild.id}:{uye.id}", {"xp": 0, "sv": 0})
    await ctx.send(embed=discord.Embed(title=f"⭐ {uye.display_name}", description=f"Seviye: **{s.get('sv',0)}** • XP: **{s.get('xp',0)}**", color=RENK))

@bot.command(name="sıralama", aliases=["siralama"])
async def siralama(ctx):
    liste = [(k, v.get("xp", 0)) for k, v in VERI["seviye"].items() if k.startswith(f"{ctx.guild.id}:")]
    liste.sort(key=lambda x: -x[1])
    if not liste: await ctx.send("⭐ XP yok."); return
    s = "".join(f"**{i}.** {(ctx.guild.get_member(int(k.split(':')[1])) or k.split(':')[1])} — {xp} XP\n" for i, (k, xp) in enumerate(liste[:10], 1))
    await ctx.send(embed=discord.Embed(title="🏆 Seviye Sıralaması", description=s, color=RENK))


# ========== BİLGİ ==========
@bot.command()
async def sunucu(ctx):
    g = ctx.guild; e = discord.Embed(title=f"ℹ️ {g.name}", color=RENK)
    if g.icon: e.set_thumbnail(url=g.icon.url)
    e.add_field(name="👥 Üye", value=str(g.member_count)); e.add_field(name="👑 Sahip", value=str(g.owner))
    e.add_field(name="📅 Kuruluş", value=g.created_at.strftime("%d.%m.%Y")); e.add_field(name="🎭 Rol", value=str(len(g.roles)))
    await ctx.send(embed=e)

@bot.command(name="kullanıcı", aliases=["kullanici"])
async def kullanici(ctx, uye: discord.Member = None):
    uye = uye or ctx.author; e = discord.Embed(title=f"👤 {uye.display_name}", color=RENK)
    e.set_thumbnail(url=uye.display_avatar.url); e.add_field(name="Kullanıcı", value=str(uye))
    e.add_field(name="Hesap", value=uye.created_at.strftime("%d.%m.%Y"))
    if uye.joined_at: e.add_field(name="Katılma", value=uye.joined_at.strftime("%d.%m.%Y"))
    await ctx.send(embed=e)

@bot.command()
async def avatar(ctx, uye: discord.Member = None):
    uye = uye or ctx.author; await ctx.send(embed=discord.Embed(title=uye.display_name, color=RENK).set_image(url=uye.display_avatar.url))

@bot.command(name="üyesayısı", aliases=["uyesayisi"])
async def uyesayisi(ctx): await ctx.send(f"👥 **{ctx.guild.member_count}** üye.")


# ========== ARAÇLAR ==========
@bot.command()
async def anket(ctx, *, soru: str = ""):
    if not soru: await ctx.send("⚠️ `!anket <soru>`"); return
    m = await ctx.send(embed=discord.Embed(title="📊 Anket", description=soru, color=RENK).set_footer(text=ctx.author.display_name))
    await m.add_reaction("👍"); await m.add_reaction("👎")

@bot.command(name="hatırlat", aliases=["hatirlat"])
async def hatirlat(ctx, dakika: int, *, mesaj: str):
    if dakika < 1: await ctx.send("⚠️ En az 1 dk."); return
    await ctx.send(f"⏰ {dakika} dk sonra hatırlatacağım."); await asyncio.sleep(dakika * 60)
    await ctx.send(f"⏰ {ctx.author.mention}: **{mesaj}**")

@bot.command()
async def hesapla(ctx, *, islem: str):
    if not re.fullmatch(r"[0-9+\-*/(). ]+", islem): await ctx.send("⚠️ Sadece sayı ve + - * / ( )"); return
    try: await ctx.send(f"🧮 **{eval(islem, {'__builtins__': {}}, {})}**")
    except Exception: await ctx.send("⚠️ Hesaplayamadım.")

@bot.command(name="seç", aliases=["sec"])
async def sec(ctx, *, secenekler: str):
    p = [x.strip() for x in secenekler.split(",") if x.strip()]
    if len(p) < 2: await ctx.send("⚠️ `!seç a, b, c`"); return
    await ctx.send(f"🤔 **{random.choice(p)}**")

@bot.command()
@commands.has_permissions(manage_messages=True)
async def duyuru(ctx, *, metin: str):
    await ctx.send(embed=discord.Embed(title="📢 Duyuru", description=metin, color=RENK).set_footer(text=ctx.author.display_name))

@bot.command()
@commands.has_permissions(manage_messages=True)
async def embed(ctx, *, metin: str):
    await ctx.send(embed=discord.Embed(description=metin, color=RENK))

@bot.command(name="sayaç", aliases=["sayac"])
async def sayac(ctx, saniye: int):
    if not 1 <= saniye <= 60: await ctx.send("⚠️ 1-60 sn."); return
    m = await ctx.send(f"⏳ {saniye}...")
    for i in range(saniye - 1, 0, -1):
        await asyncio.sleep(1)
        try: await m.edit(content=f"⏳ {i}...")
        except Exception: pass
    await asyncio.sleep(1); await m.edit(content="⏰ Süre doldu!")


# ========== HATA ==========
@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.MissingPermissions): await ctx.send("⛔ Yetkin yok.")
    elif isinstance(error, commands.MissingRequiredArgument): await ctx.send("⚠️ Eksik bilgi. `!yardım`")
    elif isinstance(error, commands.BadArgument): await ctx.send("⚠️ Hatalı giriş. `!yardım`")
    elif isinstance(error, commands.CommandNotFound): pass
    else: print(f"[hata] {error}")


if not TOKEN: print("[HATA] token.txt yok ya da boş.")
else: bot.run(TOKEN)
