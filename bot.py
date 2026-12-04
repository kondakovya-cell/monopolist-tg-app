import asyncio
import logging
import os
import copy
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F, Router
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from game_logic import load_game, save_game, init_new_game, COLOR_EMOJIS, DEFAULT_STREETS
try:
    from config import BOT_TOKEN
except ImportError:
    BOT_TOKEN = ""

load_dotenv()
if not BOT_TOKEN:
    BOT_TOKEN = os.getenv("BOT_TOKEN", "")

logging.basicConfig(level=logging.INFO)
router = Router()

# Global game state cache
game_state = load_game()
if not game_state:
    game_state = init_new_game(["Игрок 1", "Игрок 2"])

def save_and_push_undo(state):
    snapshot = {
        "players": copy.deepcopy(state["players"]),
        "streets": copy.deepcopy(state["streets"]),
        "history": list(state["history"]),
        "dangerous_beast_global_turns": state.get("dangerous_beast_global_turns", 0)
    }
    state.setdefault("undo_stack", []).append(snapshot)
    if len(state["undo_stack"]) > 20:
        state["undo_stack"].pop(0)
    save_game(state)

# --- KEYBOARDS ---
def get_main_menu_kb():
    web_app_url = os.getenv("WEB_APP_URL", "https://your-streamlit-app.streamlit.app")
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📱 Открыть игру (Mini App)", web_app=WebAppInfo(url=web_app_url))],
        [InlineKeyboardButton(text="🛒 Покупка улицы", callback_data="act_buy"),
         InlineKeyboardButton(text="💸 Оплата ренты", callback_data="act_rent")],
        [InlineKeyboardButton(text="🔨 Аукцион", callback_data="act_auction"),
         InlineKeyboardButton(text="🏁 Проход (+200)", callback_data="act_go")],
        [InlineKeyboardButton(text="🛸 Телепорт (-100)", callback_data="act_tele"),
         InlineKeyboardButton(text="🚨 Тюрьма", callback_data="act_jail")],
        [InlineKeyboardButton(text="🃏 Событие", callback_data="act_event"),
         InlineKeyboardButton(text="💸 Перевод / Сделка", callback_data="act_transfer")],
        [InlineKeyboardButton(text="📊 Статистика", callback_data="act_stats"),
         InlineKeyboardButton(text="📜 Лог", callback_data="act_history")],
        [InlineKeyboardButton(text="↩️ Отменить последнее действие", callback_data="act_undo"),
         InlineKeyboardButton(text="🔄 Новая игра", callback_data="act_reset")]
    ])

def get_players_kb(action_prefix):
    players = list(game_state["players"].keys())
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=p, callback_data=f"{action_prefix}:{p}")] for p in players
    ] + [[InlineKeyboardButton(text="🔙 Назад в меню", callback_data="menu")]])

@router.message(Command("start"))
async def cmd_start(message: Message):
    text = (
        "🏦 **Терминал Монополист** 🏦\n\n"
        "Добро пожаловать в электронный терминал вашей настольной игры!\n"
        "👥 Чтобы задать свои имена и количество игроков, отправьте команду:\n"
        "`/players Имя1, Имя2, Имя3`\n\n"
        "Или выберите действие с помощью кнопок ниже:"
    )
    await message.answer(text, reply_markup=get_main_menu_kb(), parse_mode="Markdown")

@router.message(Command("players"))
async def cmd_players(message: Message):
    global game_state
    args = message.text.split(maxsplit=1)
    if len(args) > 1:
        names = [n.strip() for n in args[1].split(",") if n.strip()]
        if len(names) >= 2:
            game_state = init_new_game(names)
            await message.answer(f"✅ Создана новая игра для {len(names)} игроков: {', '.join(names)} (у каждого по 1500 ₽).", reply_markup=get_main_menu_kb())
            return
    await message.answer(
        "⚠️ Укажите имена игроков через запятую после команды `/players`.\n"
        "Пример: `/players Алексей, Мария, Иван, Ольга`",
        parse_mode="Markdown"
    )

@router.callback_query(F.data == "menu")
async def cb_menu(callback: CallbackQuery):
    await callback.message.edit_text(
        "🏦 **Терминал Монополист** 🏦\nГлавное меню:",
        reply_markup=get_main_menu_kb(),
        parse_mode="Markdown"
    )
    await callback.answer()

@router.callback_query(F.data == "act_reset")
async def cb_reset_request(callback: CallbackQuery):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⏳ Защита от случайного нажатия (5 сек)...", callback_data="noop")],
        [InlineKeyboardButton(text="🔙 Отмена", callback_data="menu")]
    ])
    await callback.message.edit_text(
        "⚠️ **ВНИМАНИЕ!** Вы запросили сброс всей игры.\n⏳ Подождите 5 секунд для разблокировки подтверждения...",
        reply_markup=kb,
        parse_mode="Markdown"
    )
    await asyncio.sleep(5)
    
    kb_ready = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⚠️ ДА, СБРОСИТЬ ИГРУ ОКОНЧАТЕЛЬНО", callback_data="act_reset_confirm")],
        [InlineKeyboardButton(text="🔙 Отмена", callback_data="menu")]
    ])
    try:
        await callback.message.edit_text(
            "⚠️ **ВНИМАНИЕ!** Защита снята. Нажмите кнопку ниже для подтверждения сброса игры:",
            reply_markup=kb_ready,
            parse_mode="Markdown"
        )
    except Exception:
        pass
    await callback.answer()

@router.callback_query(F.data == "act_reset_confirm")
async def cb_reset_confirmed(callback: CallbackQuery):
    global game_state
    game_state = init_new_game(["Игрок 1", "Игрок 2"])
    await callback.message.edit_text(
        "🔄 Игра полностью сброшена! Созданы два игрока: Игрок 1 и Игрок 2 (по 1500 ₽).",
        reply_markup=get_main_menu_kb(),
        parse_mode="Markdown"
    )
    await callback.answer()

@router.callback_query(F.data == "act_undo")
async def cb_undo(callback: CallbackQuery):
    global game_state
    if game_state.get("undo_stack"):
        last = game_state["undo_stack"].pop()
        game_state["players"] = last["players"]
        game_state["streets"] = last["streets"]
        game_state["history"] = last["history"]
        game_state["dangerous_beast_global_turns"] = last.get("dangerous_beast_global_turns", 0)
        save_game(game_state)
        await callback.message.edit_text("↩️ Последнее действие отменено!", reply_markup=get_main_menu_kb())
    else:
        await callback.answer("История отмен пуста!", show_alert=True)

@router.callback_query(F.data == "act_stats")
async def cb_stats(callback: CallbackQuery):
    text = "📊 **СТАТИСТИКА ИГРЫ**\n\n"
    for p_name, p_data in game_state["players"].items():
        text += f"👤 **{p_name}** — Баланс: **{p_data['balance']} ₽** {'| 🚨 В тюрьме' if p_data['in_jail'] else ''}\n"
        p_streets = [s for s in game_state["streets"].values() if s["owner"] == p_name]
        if p_streets:
            for s in p_streets:
                s_id = [k for k, v in game_state["streets"].items() if v == s][0]
                emoji = COLOR_EMOJIS.get(s["color"], "⬜")
                text += f"    • {emoji} #{s_id} {s['name']} (Ур. {s['house_level']+1})\n"
        else:
            text += "    • Нет улиц\n"
        text += "\n"
    await callback.message.edit_text(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 Назад", callback_data="menu")]]), parse_mode="Markdown")
    await callback.answer()

@router.callback_query(F.data == "act_history")
async def cb_history(callback: CallbackQuery):
    text = "📜 **ЛОГ СОБЫТИЙ**\n\n"
    history = game_state.get("history", [])
    if history:
        for h in history[:15]:
            text += f"• {h}\n"
    else:
        text += "История пуста."
    await callback.message.edit_text(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 Назад", callback_data="menu")]]), parse_mode="Markdown")
    await callback.answer()

# --- BUY STREET ---
@router.callback_query(F.data == "act_buy")
async def cb_buy_menu(callback: CallbackQuery):
    await callback.message.edit_text(
        "🛒 Выберите игрока, который покупает улицу:",
        reply_markup=get_players_kb("buy_p")
    )
    await callback.answer()

@router.callback_query(F.data.startswith("buy_p:"))
async def cb_buy_player(callback: CallbackQuery):
    player = callback.data.split(":")[1]
    free_streets = {k: v for k, v in game_state["streets"].items() if v["owner"] == "Банк"}
    if not free_streets:
        await callback.message.edit_text("Все улицы уже куплены!", reply_markup=get_main_menu_kb())
        return
    
    kb = []
    for s_id, s_info in free_streets.items():
        emoji = COLOR_EMOJIS.get(s_info['color'], '⬜')
        kb.append([InlineKeyboardButton(text=f"#{s_id} {emoji} {s_info['name']} ({s_info['price']} ₽)", callback_data=f"buy_s:{player}:{s_id}")])
    kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="act_buy")])
    
    await callback.message.edit_text(f"🛒 Игрок **{player}**, выберите свободную улицу:", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb), parse_mode="Markdown")
    await callback.answer()

@router.callback_query(F.data.startswith("buy_s:"))
async def cb_buy_street(callback: CallbackQuery):
    _, player, s_id_str = callback.data.split(":")
    s_id = int(s_id_str)
    s_info = game_state["streets"][s_id]
    price = s_info["price"]
    
    if game_state["players"][player]["balance"] >= price:
        save_and_push_undo(game_state)
        game_state["players"][player]["balance"] -= price
        game_state["streets"][s_id]["owner"] = player
        game_state["streets"][s_id]["house_level"] = 0
        msg = f"🏠 {player} купил '{s_info['name']}' за {price} ₽ (установлен 1-й дом)."
        game_state["history"].insert(0, msg)
        save_game(game_state)
        await callback.message.edit_text(f"✅ {msg}", reply_markup=get_main_menu_kb())
    else:
        await callback.answer("У игрока недостаточно средств для покупки!", show_alert=True)

# --- PAY RENT ---
@router.callback_query(F.data == "act_rent")
async def cb_rent_menu(callback: CallbackQuery):
    await callback.message.edit_text("💸 Выберите игрока, который платит ренту (гость):", reply_markup=get_players_kb("rent_p"))
    await callback.answer()

@router.callback_query(F.data.startswith("rent_p:"))
async def cb_rent_payer(callback: CallbackQuery):
    payer = callback.data.split(":")[1]
    owned_streets = {k: v for k, v in game_state["streets"].items() if v["owner"] != "Банк" and v["owner"] != payer}
    if not owned_streets:
        await callback.message.edit_text(f"У игрока **{payer}** нет чужих улиц для оплаты ренты.", reply_markup=get_main_menu_kb(), parse_mode="Markdown")
        return
    
    kb = []
    for s_id, s_info in owned_streets.items():
        emoji = COLOR_EMOJIS.get(s_info['color'], '⬜')
        owner = s_info['owner']
        h_lvl = s_info['house_level']
        rent_amt = s_info['rent'][h_lvl]
        kb.append([InlineKeyboardButton(text=f"#{s_id} {emoji} {s_info['name']} (Вл: {owner}, Ур: {h_lvl+1}, Рента: {rent_amt}₽)", callback_data=f"rent_s:{payer}:{s_id}")])
    kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="act_rent")])
    await callback.message.edit_text(f"💸 Игрок **{payer}**, выберите улицу для оплаты ренты:", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb), parse_mode="Markdown")
    await callback.answer()

@router.callback_query(F.data.startswith("rent_s:"))
async def cb_rent_street(callback: CallbackQuery):
    _, payer, s_id_str = callback.data.split(":")
    s_id = int(s_id_str)
    s_info = game_state["streets"][s_id]
    owner = s_info["owner"]
    h_lvl = s_info["house_level"]
    
    is_dangerous_beast = game_state.get("dangerous_beast_global_turns", 0) > 0
    rent_amt = s_info["rent"][0] if is_dangerous_beast else s_info["rent"][h_lvl]
    
    payer_bal = game_state["players"][payer]["balance"]
    
    if payer_bal >= rent_amt:
        save_and_push_undo(game_state)
        game_state["players"][payer]["balance"] -= rent_amt
        game_state["players"].setdefault(owner, {"balance": 1500, "in_jail": False})
        game_state["players"][owner]["balance"] += rent_amt
        
        if is_dangerous_beast:
            game_state["dangerous_beast_global_turns"] -= 1
        if h_lvl < 4:
            s_info["house_level"] += 1
            
        msg = f"💸 {payer} заплатил ренту {rent_amt} ₽ игроку {owner} за '{s_info['name']}' (уровень дома вырос до {h_lvl+2 if h_lvl<4 else 5})."
        if is_dangerous_beast:
            msg += " [Опасный зверь]"
        game_state["history"].insert(0, msg)
        save_game(game_state)
        await callback.message.edit_text(f"✅ {msg}", reply_markup=get_main_menu_kb())
    else:
        deficit = rent_amt - payer_bal
        payer_streets = {k: v for k, v in game_state["streets"].items() if v["owner"] == payer}
        if not payer_streets:
            save_and_push_undo(game_state)
            msg = f"🏳️ {payer} обанкротился при уплате ренты {rent_amt} ₽ игроку {owner} (нет средств и нет улиц)."
            game_state["history"].insert(0, msg)
            save_game(game_state)
            await callback.message.edit_text(f"✅ {msg}", reply_markup=get_main_menu_kb())
            return
        kb = []
        for p_id, p_info in payer_streets.items():
            emoji = COLOR_EMOJIS.get(p_info['color'], '⬜')
            kb.append([InlineKeyboardButton(text=f"🤝 Передать #{p_id} {emoji} {p_info['name']} (+{p_info['price']}₽)", callback_data=f"rent_debt_tr:{payer}:{owner}:{s_id}:{rent_amt}:{p_id}")])
        kb.append([InlineKeyboardButton(text="🏳️ Объявить банкротство", callback_data=f"rent_debt_bankrupt:{payer}:{owner}:{rent_amt}")])
        kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="act_rent")])
        
        await callback.message.edit_text(
            f"⚠️ У игрока **{payer}** недостаточно средств для оплаты ренты **{rent_amt} ₽** за '{s_info['name']}' (баланс: **{payer_bal} ₽**, дефицит: **{deficit} ₽**).\n"
            f"Передайте улицы кредитору (**{owner}**) в счет погашения долга или объявите банкротство:",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=kb),
            parse_mode="Markdown"
        )

@router.callback_query(F.data.startswith("rent_debt_tr:"))
async def cb_rent_debt_transfer(callback: CallbackQuery):
    _, payer, owner, s_id_target_str, rent_amt_str, p_id_str = callback.data.split(":")
    s_id_target = int(s_id_target_str)
    rent_amt = int(rent_amt_str)
    p_id = int(p_id_str)
    
    save_and_push_undo(game_state)
    p_info = game_state["streets"][p_id]
    prop_price = p_info["price"]
    
    p_info["owner"] = owner
    p_info["house_level"] = 0
    game_state["players"][payer]["balance"] += prop_price
    
    payer_bal = game_state["players"][payer]["balance"]
    
    if payer_bal >= rent_amt:
        game_state["players"][payer]["balance"] -= rent_amt
        game_state["players"].setdefault(owner, {"balance": 1500, "in_jail": False})
        game_state["players"][owner]["balance"] += rent_amt
        
        target_s_info = game_state["streets"][s_id_target]
        h_lvl = target_s_info["house_level"]
        if h_lvl < 4:
            target_s_info["house_level"] += 1
            
        msg = f"🤝 {payer} передал улицу '{p_info['name']}' ({prop_price} ₽) кредитору {owner} и успешно погасил ренту {rent_amt} ₽ за '{target_s_info['name']}'."
        game_state["history"].insert(0, msg)
        save_game(game_state)
        await callback.message.edit_text(f"✅ {msg}", reply_markup=get_main_menu_kb())
    else:
        deficit = rent_amt - payer_bal
        payer_streets = {k: v for k, v in game_state["streets"].items() if v["owner"] == payer}
        kb = []
        for rem_id, rem_info in payer_streets.items():
            emoji = COLOR_EMOJIS.get(rem_info['color'], '⬜')
            kb.append([InlineKeyboardButton(text=f"🤝 Передать #{rem_id} {emoji} {rem_info['name']} (+{rem_info['price']}₽)", callback_data=f"rent_debt_tr:{payer}:{owner}:{s_id_target}:{rent_amt}:{rem_id}")])
        kb.append([InlineKeyboardButton(text="🏳️ Объявить банкротство", callback_data=f"rent_debt_bankrupt:{payer}:{owner}:{rent_amt}")])
        kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="act_rent")])
        
        await callback.message.edit_text(
            f"⚠️ Баланс после передачи: **{payer_bal} ₽**. Требуется: **{rent_amt} ₽** (дефицит: **{deficit} ₽**).\n"
            f"Выберите еще улицу для передачи кредитору или объявите банкротство:",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=kb),
            parse_mode="Markdown"
        )

@router.callback_query(F.data.startswith("rent_debt_bankrupt:"))
async def cb_rent_debt_bankrupt(callback: CallbackQuery):
    _, payer, owner, rent_amt_str = callback.data.split(":")
    rent_amt = int(rent_amt_str)
    
    save_and_push_undo(game_state)
    transferred = []
    for s_id, s_info in game_state["streets"].items():
        if s_info["owner"] == payer:
            s_info["owner"] = owner
            s_info["house_level"] = 0
            transferred.append(s_info["name"])
            
    msg = f"🏳️ {payer} объявлен банкротом (не смог выплатить ренту {rent_amt} ₽ игроку {owner}). Все улицы ({', '.join(transferred) if transferred else 'нет улиц'}) переданы кредитору {owner}."
    game_state["history"].insert(0, msg)
    save_game(game_state)
    await callback.message.edit_text(f"✅ {msg}", reply_markup=get_main_menu_kb())

# --- AUCTION ---
@router.callback_query(F.data == "act_auction")
async def cb_auction_menu(callback: CallbackQuery):
    await callback.message.edit_text("🔨 Выберите игрока-победителя аукциона:", reply_markup=get_players_kb("auc_p"))
    await callback.answer()

@router.callback_query(F.data.startswith("auc_p:"))
async def cb_auction_player(callback: CallbackQuery):
    player = callback.data.split(":")[1]
    free_streets = {k: v for k, v in game_state["streets"].items() if v["owner"] == "Банк"}
    if not free_streets:
        await callback.message.edit_text("Все улицы уже куплены!", reply_markup=get_main_menu_kb())
        return
    
    kb = []
    for s_id, s_info in free_streets.items():
        emoji = COLOR_EMOJIS.get(s_info['color'], '⬜')
        kb.append([InlineKeyboardButton(text=f"#{s_id} {emoji} {s_info['name']} (Номинал: {s_info['price']} ₽)", callback_data=f"auc_s:{player}:{s_id}:{s_info['price']}")])
    kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="act_auction")])
    await callback.message.edit_text(f"🔨 Победитель **{player}**. Выберите улицу для покупки по номиналу:", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb), parse_mode="Markdown")
    await callback.answer()

@router.callback_query(F.data.startswith("auc_s:"))
async def cb_auction_street(callback: CallbackQuery):
    _, player, s_id_str, price_str = callback.data.split(":")
    s_id = int(s_id_str)
    price = int(price_str)
    s_info = game_state["streets"][s_id]
    
    if game_state["players"][player]["balance"] >= price:
        save_and_push_undo(game_state)
        game_state["players"][player]["balance"] -= price
        game_state["streets"][s_id]["owner"] = player
        game_state["streets"][s_id]["house_level"] = 0
        msg = f"🔨 {player} выиграл аукцион и купил '{s_info['name']}' за {price} ₽ (установлен 1-й дом)."
        game_state["history"].insert(0, msg)
        save_game(game_state)
        await callback.message.edit_text(f"✅ {msg}", reply_markup=get_main_menu_kb())
    else:
        await callback.answer("У игрока недостаточно средств для этой ставки!", show_alert=True)

# --- GO BONUS (+200) ---
@router.callback_query(F.data == "act_go")
async def cb_go_menu(callback: CallbackQuery):
    await callback.message.edit_text("🏁 Выберите игрока для начисления бонуса (+200 ₽):", reply_markup=get_players_kb("go_p"))
    await callback.answer()

@router.callback_query(F.data.startswith("go_p:"))
async def cb_go_give(callback: CallbackQuery):
    player = callback.data.split(":")[1]
    save_and_push_undo(game_state)
    game_state["players"][player]["balance"] += 200
    msg = f"🏁 {player} получил 200 ₽ за проход через «ВПЕРЕД»."
    game_state["history"].insert(0, msg)
    save_game(game_state)
    await callback.message.edit_text(f"✅ {msg}", reply_markup=get_main_menu_kb())

# --- TELEPORT (-100) ---
@router.callback_query(F.data == "act_tele")
async def cb_tele_menu(callback: CallbackQuery):
    await callback.message.edit_text("🛸 Выберите игрока для телепортации (стоимость 100 ₽):", reply_markup=get_players_kb("tele_p"))
    await callback.answer()

@router.callback_query(F.data.startswith("tele_p:"))
async def cb_tele_player(callback: CallbackQuery):
    player = callback.data.split(":")[1]
    if game_state["players"][player]["balance"] < 100:
        await callback.answer("У игрока недостаточно средств (нужно 100 ₽)!", show_alert=True)
        return
    
    kb = []
    for s_id, s_info in game_state["streets"].items():
        emoji = COLOR_EMOJIS.get(s_info['color'], '⬜')
        kb.append([InlineKeyboardButton(text=f"#{s_id} {emoji} {s_info['name']} ({s_info['owner']})", callback_data=f"tele_s:{player}:{s_id}")])
    kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="act_tele")])
    await callback.message.edit_text(f"🛸 Выберите целевую улицу для телепортации {player}:", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))

@router.callback_query(F.data.startswith("tele_s:"))
async def cb_tele_target(callback: CallbackQuery):
    _, player, s_id_str = callback.data.split(":")
    s_id = int(s_id_str)
    save_and_push_undo(game_state)
    game_state["players"][player]["balance"] -= 100
    s_info = game_state["streets"][s_id]
    msg = f"🛸 {player} заплатил 100 ₽ и телепортировался на '{s_info['name']}'."
    game_state["history"].insert(0, msg)
    save_game(game_state)
    await callback.message.edit_text(f"✅ {msg}", reply_markup=get_main_menu_kb())

# --- PRISON ---
@router.callback_query(F.data == "act_jail")
async def cb_jail_menu(callback: CallbackQuery):
    await callback.message.edit_text("🚨 Выберите игрока для управления тюрьмой:", reply_markup=get_players_kb("jail_p"))
    await callback.answer()

@router.callback_query(F.data.startswith("jail_p:"))
async def cb_jail_player(callback: CallbackQuery):
    player = callback.data.split(":")[1]
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🚨 Отправить в тюрьму", callback_data=f"jail_do:{player}:send")],
        [InlineKeyboardButton(text="🔓 Залог (100 ₽)", callback_data=f"jail_do:{player}:bail")],
        [InlineKeyboardButton(text="🔓 Выбросил дубль", callback_data=f"jail_do:{player}:double")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="act_jail")]
    ])
    await callback.message.edit_text(f"🚨 Управление тюрьмой для **{player}**:", reply_markup=kb, parse_mode="Markdown")

@router.callback_query(F.data.startswith("jail_do:"))
async def cb_jail_action(callback: CallbackQuery):
    _, player, action = callback.data.split(":")
    save_and_push_undo(game_state)
    if action == "send":
        game_state["players"][player]["in_jail"] = True
        msg = f"🚨 {player} отправлен в тюрьму."
    elif action == "bail":
        if game_state["players"][player]["balance"] >= 100:
            game_state["players"][player]["balance"] -= 100
            game_state["players"][player]["in_jail"] = False
            msg = f"🔓 {player} заплатил залог 100 ₽ и вышел из тюрьмы."
        else:
            await callback.answer("Недостаточно средств для залога!", show_alert=True)
            return
    else:
        game_state["players"][player]["in_jail"] = False
        msg = f"🔓 {player} выбросил дубль и вышел из тюрьмы."
        
    game_state["history"].insert(0, msg)
    save_game(game_state)
    await callback.message.edit_text(f"✅ {msg}", reply_markup=get_main_menu_kb())

# --- EVENT CARDS ---
EVENT_CARDS_LIST = [
    "Быстро растущий город (Телепорт + покупка/рента)",
    "Сделка недели (Телепорт + покупка/рента)",
    "Выгодное предложение (Телепорт + покупка/рента)",
    "Недовольные жильцы (Рента до минимума)",
    "Дом снесен (Рента до минимума)",
    "Проливной дождь (Рента до минимума)",
    "Развитие инфраструктуры (Рента группы +1)",
    "Снижение преступности (Рента группы +1)",
    "Престижный район (Рента группы +1)",
    "Фу! Ну и запах! (Рента стороны поля -1)",
    "Внезапный ураган (Рента группы -1)",
    "Прокатись с ветерком! (Рента стороны поля +1)",
    "Под защитой (Рента вам +1, соседям -1)",
    "Танцы до утра (Рента вам +1, соседям -1)",
    "Заслуженная награда (Получить по 200 с игроком)",
    "Новый инвестор (Получить по 200 с игроком)",
    "Спор (Обмен карточкой собственности с игроком)",
    "Дом с привидениями (Обмен карточкой собственности с игроком)",
    "Дорожный налог (Уплата 50 за каждый объект)",
    "Ж/д проезд закрыт (Все на парковку, без GO)",
    "Опасный зверь (Следующие 2 ренты по 1 уровню)",
    "Произведение искусства (Рента сразу до 5 уровня!)",
    "Новые видеокамеры (Отправить конкурента в тюрьму)"
]

@router.callback_query(F.data == "act_event")
async def cb_event_menu(callback: CallbackQuery):
    await callback.message.edit_text("🃏 Выберите игрока, который вытянул карточку события:", reply_markup=get_players_kb("ev_p"))
    await callback.answer()

@router.callback_query(F.data.startswith("ev_p:"))
async def cb_event_player(callback: CallbackQuery):
    player = callback.data.split(":")[1]
    kb = []
    for card in EVENT_CARDS_LIST[:10]: # First 10
        kb.append([InlineKeyboardButton(text=card[:40], callback_data=f"ev_card:{player}:{card[:20]}")])
    kb.append([InlineKeyboardButton(text="➡️ Следующие карточки", callback_data=f"ev_page2:{player}")])
    kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="act_event")])
    await callback.message.edit_text(f"🃏 {player}, выберите карточку события:", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))

@router.callback_query(F.data.startswith("ev_page2:"))
async def cb_event_page2(callback: CallbackQuery):
    player = callback.data.split(":")[1]
    kb = []
    for card in EVENT_CARDS_LIST[10:]:
        kb.append([InlineKeyboardButton(text=card[:40], callback_data=f"ev_card:{player}:{card[:20]}")])
    kb.append([InlineKeyboardButton(text="⬅️ Назад к первой странице", callback_data=f"ev_p:{player}")])
    await callback.message.edit_text(f"🃏 {player}, выберите карточку события (стр. 2):", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))

@router.callback_query(F.data.startswith("ev_card:"))
async def cb_event_apply(callback: CallbackQuery):
    _, player, card_short = callback.data.split(":")
    card = next((c for c in EVENT_CARDS_LIST if c.startswith(card_short)), EVENT_CARDS_LIST[0])
    
    if "Произведение искусства" in card:
        p_streets = {k: v for k, v in game_state["streets"].items() if v["owner"] == player}
        if not p_streets:
            await callback.answer("У этого игрока нет улиц.", show_alert=True)
            return
        kb = []
        for s_id, s_info in p_streets.items():
            emoji = COLOR_EMOJIS.get(s_info['color'], '⬜')
            kb.append([InlineKeyboardButton(text=f"#{s_id} {emoji} {s_info['name']}", callback_data=f"ev_act:art:{player}:{s_id}")])
        kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="act_event")])
        await callback.message.edit_text(f"🎨 Выберите вашу улицу для поднятия ренты до 5-го уровня:", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))
        
    elif any(k in card for k in ["Недовольные жильцы", "Дом снесен", "Проливной дождь"]):
        all_owned = {k: v for k, v in game_state["streets"].items() if v["owner"] != "Банк"}
        if not all_owned:
            await callback.answer("Нет купленных улиц.", show_alert=True)
            return
        kb = []
        for s_id, s_info in all_owned.items():
            emoji = COLOR_EMOJIS.get(s_info['color'], '⬜')
            kb.append([InlineKeyboardButton(text=f"#{s_id} {emoji} {s_info['name']} (Вл: {s_info['owner']})", callback_data=f"ev_act:min:{player}:{s_id}")])
        kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="act_event")])
        await callback.message.edit_text(f"📉 Выберите улицу, чья рента снижается до 1-го уровня:", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))
        
    elif "рента группы +1" in card.lower():
        colors = list(set([v["color"] for v in game_state["streets"].values()]))
        kb = []
        for col in colors:
            emoji = COLOR_EMOJIS.get(col, '⬜')
            kb.append([InlineKeyboardButton(text=f"{emoji} {col}", callback_data=f"ev_act:col_up:{player}:{col}")])
        kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="act_event")])
        await callback.message.edit_text(f"📈 Выберите цветную группу улиц для повышения ренты (+1):", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))
        
    elif "Внезапный ураган" in card:
        colors = list(set([v["color"] for v in game_state["streets"].values()]))
        kb = []
        for col in colors:
            emoji = COLOR_EMOJIS.get(col, '⬜')
            kb.append([InlineKeyboardButton(text=f"{emoji} {col}", callback_data=f"ev_act:col_dn:{player}:{col}")])
        kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="act_event")])
        await callback.message.edit_text(f"📉 Выберите цветную группу улиц для понижения ренты (-1):", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))
        
    elif any(k in card for k in ["Фу! Ну и запах!", "Прокатись с ветерком!"]):
        sides = [
            ("1-5 улицы (Мясницкая — Знаменка)", 0),
            ("6-11 улицы (Петровка — Гагарина)", 1),
            ("12-17 улицы (Варварка — Смоленская)", 2),
            ("18-22 улицы (Бронная — Охотный ряд)", 3)
        ]
        is_plus = "ветерком" in card
        kb = []
        for s_name, s_idx in sides:
            kb.append([InlineKeyboardButton(text=s_name, callback_data=f"ev_act:side:{player}:{'plus' if is_plus else 'minus'}:{s_idx}")])
        kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="act_event")])
        await callback.message.edit_text(f"🧭 Выберите сторону поля:", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))
        
    elif any(k in card for k in ["Под защитой", "Танцы до утра"]):
        p_streets = {k: v for k, v in game_state["streets"].items() if v["owner"] == player}
        if not p_streets:
            await callback.answer("У вас нет улиц.", show_alert=True)
            return
        kb = []
        for s_id, s_info in p_streets.items():
            emoji = COLOR_EMOJIS.get(s_info['color'], '⬜')
            kb.append([InlineKeyboardButton(text=f"#{s_id} {emoji} {s_info['name']} (Ур: {s_info['house_level']+1})", callback_data=f"ev_act:dual_my:{player}:{s_id}")])
        kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="act_event")])
        await callback.message.edit_text(f"📈 Выберите вашу улицу для повышения (+1):", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))
        
    elif any(k in card for k in ["Спор", "Дом с привидениями"]):
        other_players = [p for p in game_state["players"] if p != player]
        if not other_players:
            await callback.answer("Нет других игроков в игре.", show_alert=True)
            return
        kb = []
        for p in other_players:
            kb.append([InlineKeyboardButton(text=p, callback_data=f"ev_act:swap_p:{player}:{p}")])
        kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="act_event")])
        await callback.message.edit_text(f"🔄 С каким игроком меняемся собственностью?", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))
        
    elif "Новые видеокамеры" in card:
        other_players = [p for p in game_state["players"] if p != player]
        if not other_players:
            await callback.answer("Нет других игроков в игре.", show_alert=True)
            return
        kb = []
        for p in other_players:
            kb.append([InlineKeyboardButton(text=p, callback_data=f"ev_act:jail:{player}:{p}")])
        kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="act_event")])
        await callback.message.edit_text(f"🚨 Выберите игрока для отправки в тюрьму:", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))
        
    elif any(k in card for k in ["Заслуженная награда", "Новый инвестор"]):
        other_players = [p for p in game_state["players"] if p != player]
        if not other_players:
            await callback.answer("Нет других игроков в игре.", show_alert=True)
            return
        kb = []
        for p in other_players:
            kb.append([InlineKeyboardButton(text=p, callback_data=f"ev_act:inv:{player}:{p}")])
        kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="act_event")])
        await callback.message.edit_text(f"💰 Выберите второго игрока для получения бонуса (+200 ₽):", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))
        
    elif any(k in card for k in ["Быстро растущий город", "Сделка недели", "Выгодное предложение"]):
        p_streets = {k: v for k, v in game_state["streets"].items() if v["owner"] == player}
        if not p_streets:
            await callback.answer("У этого игрока нет улиц.", show_alert=True)
            return
        kb = []
        for s_id, s_info in p_streets.items():
            emoji = COLOR_EMOJIS.get(s_info['color'], '⬜')
            kb.append([InlineKeyboardButton(text=f"#{s_id} {emoji} {s_info['name']} (Ур: {s_info['house_level']+1})", callback_data=f"ev_act:inc1:{player}:{s_id}")])
        kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="act_event")])
        await callback.message.edit_text(f"📈 Выберите вашу улицу для повышения ренты (+1):", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))
        
    elif "Дорожный налог" in card:
        count = len([s for s in game_state["streets"].values() if s["owner"] == player])
        tax_total = count * 50
        payer_bal = game_state["players"][player]["balance"]
        if payer_bal >= tax_total:
            save_and_push_undo(game_state)
            game_state["players"][player]["balance"] -= tax_total
            msg = f"🃏 {player} применил карту: '{card}'. Списан дорожный налог: {tax_total} ₽ ({count} объектов)."
            game_state["history"].insert(0, msg)
            save_game(game_state)
            await callback.message.edit_text(f"✅ {msg}", reply_markup=get_main_menu_kb())
        else:
            payer_streets = {k: v for k, v in game_state["streets"].items() if v["owner"] == player}
            if not payer_streets:
                save_and_push_undo(game_state)
                msg = f"🏳️ {player} обанкротился при уплате дорожного налога {tax_total} ₽ (нет средств и нет имущества)."
                game_state["history"].insert(0, msg)
                save_game(game_state)
                await callback.message.edit_text(f"✅ {msg}", reply_markup=get_main_menu_kb())
                return
            kb = []
            for s_id, s_info in payer_streets.items():
                emoji = COLOR_EMOJIS.get(s_info['color'], '⬜')
                kb.append([InlineKeyboardButton(text=f"🏦 Вернуть #{s_id} {emoji} {s_info['name']} (+{s_info['price']}₽)", callback_data=f"tax_ret:{player}:{s_id}:{tax_total}")])
            kb.append([InlineKeyboardButton(text="🏳️ Объявить банкротство", callback_data=f"tax_bankrupt:{player}:{tax_total}")])
            kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="act_event")])
            await callback.message.edit_text(
                f"⚠️ У игрока **{player}** не хватает средств на дорожный налог **{tax_total} ₽** (баланс: **{payer_bal} ₽**).\n"
                f"Верните улицы в Банк для покрытия налога или объявите банкротство:",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=kb),
                parse_mode="Markdown"
            )
            
    else:
        save_and_push_undo(game_state)
        msg = f"🃏 {player} применил карточку: '{card}'."
        if "Опасный зверь" in card:
            game_state["dangerous_beast_global_turns"] = 2
            msg += " ВНИМАНИЕ: Следующие 2 платежа ренты в игре будут по 1 уровню!"
        elif "Ж/д проезд закрыт" in card:
            msg += " Все игроки перемещены на Парковку."
        game_state["history"].insert(0, msg)
        save_game(game_state)
        await callback.message.edit_text(f"✅ {msg}", reply_markup=get_main_menu_kb())

@router.callback_query(F.data.startswith("ev_act:"))
async def cb_event_action(callback: CallbackQuery):
    parts = callback.data.split(":")
    action_type = parts[1]
    player = parts[2]
    
    if action_type == "art":
        s_id = int(parts[3])
        save_and_push_undo(game_state)
        game_state["streets"][s_id]["house_level"] = 4
        msg = f"🎨 {player} применил 'Произведение искусства': рента улицы '{game_state['streets'][s_id]['name']}' поднята до 5-го уровня!"
        game_state["history"].insert(0, msg)
        save_game(game_state)
        await callback.message.edit_text(f"✅ {msg}", reply_markup=get_main_menu_kb())
        
    elif action_type == "min":
        s_id = int(parts[3])
        save_and_push_undo(game_state)
        game_state["streets"][s_id]["house_level"] = 0
        msg = f"📉 Рента улицы '{game_state['streets'][s_id]['name']}' снижена до 1-го уровня."
        game_state["history"].insert(0, msg)
        save_game(game_state)
        await callback.message.edit_text(f"✅ {msg}", reply_markup=get_main_menu_kb())
        
    elif action_type == "col_up":
        color = parts[3]
        save_and_push_undo(game_state)
        upgraded = []
        for s_id, s_data in game_state["streets"].items():
            if s_data["color"] == color and s_data["owner"] != "Банк" and s_data["house_level"] < 4:
                s_data["house_level"] += 1
                upgraded.append(s_data["name"])
        msg = f"📈 Рента группы '{color}' повышена на 1 уровень для улиц: {', '.join(upgraded) if upgraded else 'нет владельцев'}."
        game_state["history"].insert(0, msg)
        save_game(game_state)
        await callback.message.edit_text(f"✅ {msg}", reply_markup=get_main_menu_kb())
        
    elif action_type == "col_dn":
        color = parts[3]
        save_and_push_undo(game_state)
        downgraded = []
        for s_id, s_data in game_state["streets"].items():
            if s_data["color"] == color and s_data["owner"] != "Банк" and s_data["house_level"] > 0:
                s_data["house_level"] -= 1
                downgraded.append(s_data["name"])
        msg = f"📉 Рента группы '{color}' снижена на 1 уровень для улиц: {', '.join(downgraded) if downgraded else 'нет подходящих улиц'}."
        game_state["history"].insert(0, msg)
        save_game(game_state)
        await callback.message.edit_text(f"✅ {msg}", reply_markup=get_main_menu_kb())
        
    elif action_type == "side":
        is_plus = (parts[3] == "plus")
        side_idx = int(parts[4])
        sides_map = {
            0: list(range(1, 6)),
            1: list(range(6, 12)),
            2: list(range(12, 18)),
            3: list(range(18, 23))
        }
        target_ids = sides_map.get(side_idx, [])
        save_and_push_undo(game_state)
        affected = []
        for s_id in target_ids:
            if s_id in game_state["streets"]:
                s_data = game_state["streets"][s_id]
                if s_data["owner"] != "Банк":
                    if is_plus and s_data["house_level"] < 4:
                        s_data["house_level"] += 1
                        affected.append(s_data["name"])
                    elif not is_plus and s_data["house_level"] > 0:
                        s_data["house_level"] -= 1
                        affected.append(s_data["name"])
        action_word = "повышена" if is_plus else "снижена"
        msg = f"🧭 Рента стороны поля {action_word} для улиц: {', '.join(affected) if affected else 'нет занятых улиц'}."
        game_state["history"].insert(0, msg)
        save_game(game_state)
        await callback.message.edit_text(f"✅ {msg}", reply_markup=get_main_menu_kb())
        
    elif action_type == "dual_my":
        my_s_id = int(parts[3])
        other_streets = {k: v for k, v in game_state["streets"].items() if v["owner"] != "Банк" and v["owner"] != player}
        if not other_streets:
            await callback.answer("У других игроков нет улиц!", show_alert=True)
            return
        kb = []
        for os_id, os_info in other_streets.items():
            emoji = COLOR_EMOJIS.get(os_info['color'], '⬜')
            kb.append([InlineKeyboardButton(text=f"#{os_id} {emoji} {os_info['name']} ({os_info['owner']}, Ур: {os_info['house_level']+1})", callback_data=f"ev_act:dual_op:{player}:{my_s_id}:{os_id}")])
        kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="act_event")])
        await callback.message.edit_text(f"🎭 Выберите улицу конкурента для понижения (-1):", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))
        
    elif action_type == "dual_op":
        my_s_id = int(parts[3])
        op_s_id = int(parts[4])
        save_and_push_undo(game_state)
        my_s = game_state["streets"][my_s_id]
        op_s = game_state["streets"][op_s_id]
        if my_s["house_level"] < 4:
            my_s["house_level"] += 1
        if op_s["house_level"] > 0:
            op_s["house_level"] -= 1
        msg = f"🎭 {player} применил эффект: рента вашей улицы '{my_s['name']}' повышена до ур. {my_s['house_level']+1}, а рента улицы '{op_s['name']}' ({op_s['owner']}) снижена до ур. {op_s['house_level']+1}."
        game_state["history"].insert(0, msg)
        save_game(game_state)
        await callback.message.edit_text(f"✅ {msg}", reply_markup=get_main_menu_kb())
        
    elif action_type == "swap_p":
        partner = parts[3]
        p1_streets = {k: v for k, v in game_state["streets"].items() if v["owner"] == player}
        if not p1_streets:
            await callback.answer("У вас нет улиц для обмена!", show_alert=True)
            return
        kb = []
        for s_id, s_info in p1_streets.items():
            emoji = COLOR_EMOJIS.get(s_info['color'], '⬜')
            kb.append([InlineKeyboardButton(text=f"#{s_id} {emoji} {s_info['name']}", callback_data=f"ev_act:swap_my:{player}:{partner}:{s_id}")])
        kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="act_event")])
        await callback.message.edit_text(f"🔄 Какую вашу улицу отдает {player}?", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))
        
    elif action_type == "swap_my":
        partner = parts[3]
        my_s_id = int(parts[4])
        p2_streets = {k: v for k, v in game_state["streets"].items() if v["owner"] == partner}
        if not p2_streets:
            await callback.answer(f"У игрока {partner} нет улиц для обмена!", show_alert=True)
            return
        kb = []
        for s_id, s_info in p2_streets.items():
            emoji = COLOR_EMOJIS.get(s_info['color'], '⬜')
            kb.append([InlineKeyboardButton(text=f"#{s_id} {emoji} {s_info['name']}", callback_data=f"ev_act:swap_do:{player}:{partner}:{my_s_id}:{s_id}")])
        kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="act_event")])
        await callback.message.edit_text(f"🔄 Какую улицу берете у {partner}?", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))
        
    elif action_type == "swap_do":
        partner = parts[3]
        my_s_id = int(parts[4])
        op_s_id = int(parts[5])
        save_and_push_undo(game_state)
        s1_name = game_state["streets"][my_s_id]["name"]
        s2_name = game_state["streets"][op_s_id]["name"]
        game_state["streets"][my_s_id]["owner"] = partner
        game_state["streets"][op_s_id]["owner"] = player
        msg = f"🔄 {player} и {partner} обменялись улицами: отдано '{s1_name}', получено '{s2_name}'."
        game_state["history"].insert(0, msg)
        save_game(game_state)
        await callback.message.edit_text(f"✅ {msg}", reply_markup=get_main_menu_kb())
        
    elif action_type == "jail":
        target = parts[3]
        save_and_push_undo(game_state)
        game_state["players"].setdefault(target, {"balance": 1500, "in_jail": False})
        game_state["players"][target]["in_jail"] = True
        msg = f"🚨 {player} применил 'Новые видеокамеры' и отправил игрока {target} в тюрьму!"
        game_state["history"].insert(0, msg)
        save_game(game_state)
        await callback.message.edit_text(f"✅ {msg}", reply_markup=get_main_menu_kb())
        
    elif action_type == "inv":
        partner = parts[3]
        save_and_push_undo(game_state)
        game_state["players"][player]["balance"] += 200
        game_state["players"].setdefault(partner, {"balance": 1500, "in_jail": False})
        game_state["players"][partner]["balance"] += 200
        msg = f"💰 {player} и {partner} получили по 200 ₽ от Банка!"
        game_state["history"].insert(0, msg)
        save_game(game_state)
        await callback.message.edit_text(f"✅ {msg}", reply_markup=get_main_menu_kb())
        
    elif action_type == "inc1":
        s_id = int(parts[3])
        save_and_push_undo(game_state)
        s_info = game_state["streets"][s_id]
        if s_info["house_level"] < 4:
            s_info["house_level"] += 1
        msg = f"📈 Рента улицы '{s_info['name']}' повышена на 1 уровень (теперь ур. {s_info['house_level']+1})."
        game_state["history"].insert(0, msg)
        save_game(game_state)
        await callback.message.edit_text(f"✅ {msg}", reply_markup=get_main_menu_kb())

@router.callback_query(F.data.startswith("tax_ret:"))
async def cb_tax_return(callback: CallbackQuery):
    _, player, s_id_str, tax_total_str = callback.data.split(":")
    s_id = int(s_id_str)
    tax_total = int(tax_total_str)
    
    save_and_push_undo(game_state)
    s_info = game_state["streets"][s_id]
    prop_price = s_info["price"]
    s_info["owner"] = "Банк"
    s_info["house_level"] = 0
    game_state["players"][player]["balance"] += prop_price
    
    payer_bal = game_state["players"][player]["balance"]
    if payer_bal >= tax_total:
        game_state["players"][player]["balance"] -= tax_total
        msg = f"🏦 {player} вернул улицу '{s_info['name']}' ({prop_price} ₽) в Банк и уплатил дорожный налог {tax_total} ₽."
        game_state["history"].insert(0, msg)
        save_game(game_state)
        await callback.message.edit_text(f"✅ {msg}", reply_markup=get_main_menu_kb())
    else:
        payer_streets = {k: v for k, v in game_state["streets"].items() if v["owner"] == player}
        if not payer_streets:
            save_and_push_undo(game_state)
            msg = f"🏳️ {player} обанкротился при уплате дорожного налога {tax_total} ₽ (не хватило средств после возврата улиц)."
            game_state["history"].insert(0, msg)
            save_game(game_state)
            await callback.message.edit_text(f"✅ {msg}", reply_markup=get_main_menu_kb())
            return
        kb = []
        for rem_id, rem_info in payer_streets.items():
            emoji = COLOR_EMOJIS.get(rem_info['color'], '⬜')
            kb.append([InlineKeyboardButton(text=f"🏦 Вернуть #{rem_id} {emoji} {rem_info['name']} (+{rem_info['price']}₽)", callback_data=f"tax_ret:{player}:{rem_id}:{tax_total}")])
        kb.append([InlineKeyboardButton(text="🏳️ Объявить банкротство", callback_data=f"tax_bankrupt:{player}:{tax_total}")])
        kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="act_event")])
        await callback.message.edit_text(
            f"⚠️ Баланс после возврата: **{payer_bal} ₽**. Требуется налог: **{tax_total} ₽**.\n"
            f"Верните еще улицу в Банк или объявить банкротство:",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=kb),
            parse_mode="Markdown"
        )

@router.callback_query(F.data.startswith("tax_bankrupt:"))
async def cb_tax_bankrupt(callback: CallbackQuery):
    _, player, tax_total_str = callback.data.split(":")
    tax_total = int(tax_total_str)
    
    save_and_push_undo(game_state)
    returned = []
    for s_id, s_info in game_state["streets"].items():
        if s_info["owner"] == player:
            s_info["owner"] = "Банк"
            s_info["house_level"] = 0
            returned.append(s_info["name"])
    msg = f"🏳️ {player} объявлен банкротом (не смог уплатить дорожный налог {tax_total} ₽). Все улицы ({', '.join(returned) if returned else 'нет улиц'}) возвращены в Банк."
    game_state["history"].insert(0, msg)
    save_game(game_state)
    await callback.message.edit_text(f"✅ {msg}", reply_markup=get_main_menu_kb())

# --- TRANSFER / DEAL ---
@router.callback_query(F.data == "act_transfer")
async def cb_transfer_menu(callback: CallbackQuery):
    await callback.message.edit_text("💸 Выберите отправителя средств:", reply_markup=get_players_kb("tr_send"))
    await callback.answer()

@router.callback_query(F.data.startswith("tr_send:"))
async def cb_transfer_sender(callback: CallbackQuery):
    sender = callback.data.split(":")[1]
    kb = []
    for p in game_state["players"]:
        if p != sender:
            kb.append([InlineKeyboardButton(text=p, callback_data=f"tr_recv:{sender}:{p}")])
    kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="act_transfer")])
    await callback.message.edit_text(f"💸 Отправитель: **{sender}**. Выберите получателя:", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb), parse_mode="Markdown")

@router.callback_query(F.data.startswith("tr_recv:"))
async def cb_transfer_receiver(callback: CallbackQuery):
    _, sender, receiver = callback.data.split(":")
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="50 ₽", callback_data=f"tr_amt:{sender}:{receiver}:50"),
         InlineKeyboardButton(text="100 ₽", callback_data=f"tr_amt:{sender}:{receiver}:100"),
         InlineKeyboardButton(text="200 ₽", callback_data=f"tr_amt:{sender}:{receiver}:200")],
        [InlineKeyboardButton(text="500 ₽", callback_data=f"tr_amt:{sender}:{receiver}:500"),
         InlineKeyboardButton(text="1000 ₽", callback_data=f"tr_amt:{sender}:{receiver}:1000")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="act_transfer")]
    ])
    await callback.message.edit_text(f"💸 Перевод от **{sender}** к **{receiver}**. Выберите сумму:", reply_markup=kb, parse_mode="Markdown")

@router.callback_query(F.data.startswith("tr_amt:"))
async def cb_transfer_amount(callback: CallbackQuery):
    _, sender, receiver, amt_str = callback.data.split(":")
    amt = int(amt_str)
    
    if game_state["players"][sender]["balance"] < amt:
        await callback.answer("У отправителя недостаточно средств!", show_alert=True)
        return
        
    save_and_push_undo(game_state)
    game_state["players"][sender]["balance"] -= amt
    game_state["players"][receiver]["balance"] += amt
    msg = f"💸 {sender} перевел {amt} ₽ -> {receiver}."
    game_state["history"].insert(0, msg)
    save_game(game_state)
    await callback.message.edit_text(f"✅ {msg}", reply_markup=get_main_menu_kb())


async def main():
    if not BOT_TOKEN:
        print("⚠️ BOT_TOKEN не задан в .env файле! Задайте BOT_TOKEN для работы Telegram бота.")
        return
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(router)
    print("🤖 Telegram бот 'Монополист' запущен и ожидает сообщений...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
