import streamlit as st
import pandas as pd
import copy
import json
import os

st.set_page_config(
    page_title="Терминал Монополист",
    page_icon="🏦",
    layout="centered"
)

SAVE_FILE = "game_state.json"

COLOR_EMOJIS = {
    "Коричневая": "🟤",
    "Голубая": "🔵",
    "Розовая": "🩷",
    "Оранжевая": "🟠",
    "Красная": "🔴",
    "Желтая": "🟡",
    "Зеленая": "🟢",
    "Фиолетовая": "🟣"
}

def save_game_to_disk():
    data = {
        "players": st.session_state.get("players", {}),
        "streets": st.session_state.get("streets", {}),
        "history": st.session_state.get("history", []),
        "player_names": st.session_state.get("player_names", []),
        "dangerous_beast_global_turns": st.session_state.get("dangerous_beast_global_turns", 0)
    }
    with open(SAVE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

def load_game_from_disk():
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return None

saved_data = load_game_from_disk()

# Sidebar for settings & player count
st.sidebar.header("⚙️ Настройки игры")
p_count = st.sidebar.selectbox("Количество игроков", [2, 3, 4, 5, 6], index=0)

# Custom player names input
if "player_names" not in st.session_state or len(st.session_state.player_names) != p_count:
    if saved_data and "player_names" in saved_data and len(saved_data["player_names"]) == p_count:
        st.session_state.player_names = saved_data["player_names"]
    else:
        st.session_state.player_names = [f"Игрок {i}" for i in range(1, p_count + 1)]

st.sidebar.subheader("✏️ Имена игроков")
custom_names = []
for i in range(p_count):
    default_name = st.session_state.player_names[i] if i < len(st.session_state.player_names) else f"Игрок {i+1}"
    name = st.sidebar.text_input(f"Игрок {i+1}", value=default_name, key=f"name_{i}")
    custom_names.append(name.strip() if name and name.strip() else f"Игрок {i+1}")

st.session_state.player_names = custom_names

# Initialize or synchronize players state immediately
if "players" not in st.session_state:
    if saved_data and "players" in saved_data:
        st.session_state.players = saved_data["players"]
    else:
        st.session_state.players = {}

for name in custom_names:
    if name not in st.session_state.players:
        st.session_state.players[name] = {"balance": 1500, "in_jail": False}

if "history" not in st.session_state:
    if saved_data and "history" in saved_data:
        st.session_state.history = saved_data["history"]
    else:
        st.session_state.history = []

if "dangerous_beast_global_turns" not in st.session_state:
    if saved_data and "dangerous_beast_global_turns" in saved_data:
        st.session_state.dangerous_beast_global_turns = saved_data["dangerous_beast_global_turns"]
    else:
        st.session_state.dangerous_beast_global_turns = 0

if "undo_stack" not in st.session_state:
    st.session_state.undo_stack = []

def save_state():
    """Save current state for Undo and disk persistence"""
    state_snapshot = {
        "players": copy.deepcopy(st.session_state.players),
        "streets": copy.deepcopy(st.session_state.streets),
        "history": list(st.session_state.history),
        "dangerous_beast_global_turns": st.session_state.get("dangerous_beast_global_turns", 0)
    }
    st.session_state.undo_stack.append(state_snapshot)
    if len(st.session_state.undo_stack) > 20:
        st.session_state.undo_stack.pop(0)
    save_game_to_disk()

# Properties (22 streets from 'Мои улицы.xlsx')
default_streets = {
    1: {"name": "Мясницкая", "color": "Коричневая", "price": 60, "rent": [30, 60, 110, 180, 370], "owner": "Банк", "house_level": 0},
    2: {"name": "Маросейка", "color": "Коричневая", "price": 60, "rent": [30, 70, 110, 180, 370], "owner": "Банк", "house_level": 0},
    3: {"name": "Неглинная", "color": "Голубая", "price": 100, "rent": [40, 70, 120, 200, 400], "owner": "Банк", "house_level": 0},
    4: {"name": "Покровская", "color": "Голубая", "price": 100, "rent": [40, 70, 120, 200, 400], "owner": "Банк", "house_level": 0},
    5: {"name": "Знаменка", "color": "Голубая", "price": 120, "rent": [50, 80, 130, 220, 430], "owner": "Банк", "house_level": 0},
    6: {"name": "Петровка", "color": "Розовая", "price": 140, "rent": [50, 90, 140, 230, 450], "owner": "Банк", "house_level": 0},
    7: {"name": "Садовая", "color": "Розовая", "price": 140, "rent": [50, 90, 140, 230, 450], "owner": "Банк", "house_level": 0},
    8: {"name": "Столешников переулок", "color": "Розовая", "price": 160, "rent": [60, 100, 150, 240, 490], "owner": "Банк", "house_level": 0},
    9: {"name": "Воздвиженка", "color": "Оранжевая", "price": 180, "rent": [70, 100, 160, 260, 500], "owner": "Банк", "house_level": 0},
    10: {"name": "Никольская", "color": "Оранжевая", "price": 180, "rent": [70, 100, 160, 260, 500], "owner": "Банк", "house_level": 0},
    11: {"name": "Гагарина площадь", "color": "Оранжевая", "price": 200, "rent": [80, 110, 170, 270, 550], "owner": "Банк", "house_level": 0},
    12: {"name": "Варварка", "color": "Красная", "price": 220, "rent": [80, 120, 190, 290, 580], "owner": "Банк", "house_level": 0},
    13: {"name": "Цветной бульвар", "color": "Красная", "price": 220, "rent": [80, 120, 190, 290, 580], "owner": "Банк", "house_level": 0},
    14: {"name": "Пушкинская площадь", "color": "Красная", "price": 240, "rent": [90, 130, 200, 300, 600], "owner": "Банк", "house_level": 0},
    15: {"name": "Лубянка", "color": "Желтая", "price": 260, "rent": [100, 140, 210, 320, 650], "owner": "Банк", "house_level": 0},
    16: {"name": "Мояковского площадь", "color": "Желтая", "price": 260, "rent": [100, 140, 210, 320, 650], "owner": "Банк", "house_level": 0},
    17: {"name": "Смоленская площадь", "color": "Желтая", "price": 280, "rent": [110, 150, 220, 330, 670], "owner": "Банк", "house_level": 0},
    18: {"name": "Бронная", "color": "Зеленая", "price": 300, "rent": [110, 160, 230, 350, 700], "owner": "Банк", "house_level": 0},
    19: {"name": "Моховая", "color": "Зеленая", "price": 300, "rent": [110, 160, 230, 350, 700], "owner": "Банк", "house_level": 0},
    20: {"name": "Кузнецкий мост", "color": "Зеленая", "price": 320, "rent": [120, 170, 240, 360, 720], "owner": "Банк", "house_level": 0},
    21: {"name": "Кутузовский", "color": "Фиолетовая", "price": 350, "rent": [130, 180, 250, 370, 750], "owner": "Банк", "house_level": 0},
    22: {"name": "Охотный ряд", "color": "Фиолетовая", "price": 400, "rent": [150, 200, 280, 400, 800], "owner": "Банк", "house_level": 0},
}

if "streets" not in st.session_state:
    if saved_data and "streets" in saved_data:
        st.session_state.streets = {int(k): v for k, v in saved_data["streets"].items()}
    else:
        st.session_state.streets = default_streets

if st.sidebar.button("🔄 Сбросить игру полностью"):
    st.session_state["reset_stage"] = "confirm"
    st.rerun()

if st.session_state.get("reset_stage") == "confirm":
    st.sidebar.error("⚠️ ВНИМАНИЕ: Сброс удалит весь прогресс!")
    if st.sidebar.button("✅ Да, сбросить игру окончательно"):
        st.session_state.players = {name: {"balance": 1500, "in_jail": False} for name in custom_names}
        st.session_state.streets = copy.deepcopy(default_streets)
        st.session_state.history = []
        st.session_state.undo_stack = []
        st.session_state["reset_stage"] = None
        if os.path.exists(SAVE_FILE):
            os.remove(SAVE_FILE)
        st.sidebar.success("Игра сброшена!")
        st.rerun()
    if st.sidebar.button("❌ Отмена сброса"):
        st.session_state["reset_stage"] = None
        st.rerun()

players_list = custom_names

st.title("🏦 Монополист: Умный Терминал")

# --- UNDO BUTTON ---
if st.session_state.undo_stack:
    if st.button("↩️ Отменить последнее действие"):
        last_state = st.session_state.undo_stack.pop()
        st.session_state.players = last_state["players"]
        st.session_state.streets = last_state["streets"]
        st.session_state.history = last_state["history"]
        st.session_state.dangerous_beast_global_turns = last_state.get("dangerous_beast_global_turns", 0)
        save_game_to_disk()
        st.success("Последнее действие отменено!")
        st.rerun()

# --- ALWAYS VISIBLE PLAYER BALANCES ---
st.subheader("💰 Балансы игроков")
cols = st.columns(len(players_list))
for idx, p_name in enumerate(players_list):
    st.session_state.players.setdefault(p_name, {"balance": 1500, "in_jail": False})
    p_data = st.session_state.players[p_name]
    with cols[idx]:
        st.metric(label=p_name, value=f"{p_data['balance']} ₽", delta="Тюрьма" if p_data['in_jail'] else None)

st.markdown("---")

# --- ACTION BUTTONS (Always visible) ---
action = st.radio(
    "Выберите действие:",
    [
        "🛒 Покупка улицы",
        "💸 Оплата ренты",
        "🔨 Аукцион",
        "🏁 Проход (+200)",
        "🛸 Телепорт (Расположение)",
        "🚨 Тюрьма",
        "🃏 Событие",
        "💸 Перевод / Сделка"
    ],
    horizontal=True
)

st.markdown("---")

# Helper for quick player selection via touch buttons
def select_player(key_prefix):
    st.write("👤 **Выберите игрока:**")
    p_cols = st.columns(len(players_list))
    selected = st.session_state.get(f"{key_prefix}_sel", players_list[0])
    if selected not in players_list:
        selected = players_list[0]
        st.session_state[f"{key_prefix}_sel"] = selected
    for idx, p in enumerate(players_list):
        with p_cols[idx]:
            btn_label = f"👉 {p}" if selected == p else p
            if st.button(btn_label, key=f"{key_prefix}_btn_{p}"):
                st.session_state[f"{key_prefix}_sel"] = p
                st.rerun()
    chosen = st.session_state.get(f"{key_prefix}_sel", players_list[0])
    st.session_state.players.setdefault(chosen, {"balance": 1500, "in_jail": False})
    return chosen


# 1. PURCHASE PROPERTY
if action == "🛒 Покупка улицы":
    st.subheader("🛒 Покупка недвижимости")
    active_p = select_player("buy")
    
    free_streets = {k: v for k, v in st.session_state.streets.items() if v["owner"] == "Банк"}
    if free_streets:
        street_choice = st.selectbox(
            "Свободные улицы", 
            options=list(free_streets.keys()), 
            format_func=lambda x: f"#{x} {COLOR_EMOJIS.get(free_streets[x]['color'], '⬜')} {free_streets[x]['name']} ({free_streets[x]['price']} ₽)"
        )
        s_info = free_streets[street_choice]
        st.write(f"🏷️ Цена: **{s_info['price']} ₽** (При покупке сразу ставится **1-й дом** с базовой рентой!)")
        
        if st.button("💳 Купить улицу"):
            save_state()
            price = s_info["price"]
            if st.session_state.players[active_p]["balance"] >= price:
                st.session_state.players[active_p]["balance"] -= price
                st.session_state.streets[street_choice]["owner"] = active_p
                st.session_state.streets[street_choice]["house_level"] = 0 # index 0 = 1st house rent
                msg = f"🏠 {active_p} купил '{s_info['name']}' за {price} ₽ (установлен 1-й дом)."
                st.session_state.history.insert(0, msg)
                save_game_to_disk()
                st.success(msg)
                st.rerun()
            else:
                st.error("❌ Недостаточно средств для покупки!")
    else:
        st.info("Все улицы уже куплены!")

# 1.5. AUCTION PROPERTY
elif action == "🔨 Аукцион":
    st.subheader("🔨 Аукцион недвижимости")
    st.write("👤 **Победитель аукциона (кто покупает):**")
    auction_buyer = select_player("auction_buyer")
    
    free_streets = {k: v for k, v in st.session_state.streets.items() if v["owner"] == "Банк"}
    if free_streets:
        street_choice = st.selectbox(
            "Свободные улицы для аукциона", 
            options=list(free_streets.keys()), 
            format_func=lambda x: f"#{x} {COLOR_EMOJIS.get(free_streets[x]['color'], '⬜')} {free_streets[x]['name']} (Номинал: {free_streets[x]['price']} ₽)",
            key="auction_street_choice"
        )
        s_info = free_streets[street_choice]
        
        auction_price = st.number_input(
            "Итоговая цена аукциона (₽)", 
            min_value=1, 
            value=s_info["price"], 
            step=50, 
            key="auction_price_input"
        )
        
        buyer_bal = st.session_state.players[auction_buyer]["balance"]
        st.write(f"🏷️ Улица: **{s_info['name']}** | Победитель: **{auction_buyer}** | Ставка: **{auction_price} ₽** (Баланс: {buyer_bal} ₽)")
        
        if st.button("🔨 Продать по итогам аукциона"):
            save_state()
            if buyer_bal >= auction_price:
                st.session_state.players[auction_buyer]["balance"] -= auction_price
                st.session_state.streets[street_choice]["owner"] = auction_buyer
                st.session_state.streets[street_choice]["house_level"] = 0 # 1st house
                msg = f"🔨 {auction_buyer} выиграл аукцион и купил '{s_info['name']}' за {auction_price} ₽ (установлен 1-й дом)."
                st.session_state.history.insert(0, msg)
                save_game_to_disk()
                st.success(msg)
                st.rerun()
            else:
                st.error("❌ У выбранного игрока недостаточно средств для оплаты этой ставки на аукционе!")
    else:
        st.info("Все улицы уже куплены!")

# 2. PAY RENT
elif action == "💸 Оплата ренты":
    st.subheader("💸 Оплата ренты")
    st.write("👤 **Кто платит (гость):**")
    payer = select_player("rent_payer")
    
    owned_streets = {k: v for k, v in st.session_state.streets.items() if v["owner"] != "Банк" and v["owner"] != payer}
    if owned_streets:
        street_id = st.selectbox(
            "На какую улицу наступили?",
            options=list(owned_streets.keys()),
            format_func=lambda x: f"#{x} {COLOR_EMOJIS.get(owned_streets[x]['color'], '⬜')} {owned_streets[x]['name']} (Владелец: {owned_streets[x]['owner']}, Уровень дома: {owned_streets[x]['house_level']+1})"
        )
        s_info = owned_streets[street_id]
        owner = s_info["owner"]
        st.session_state.players.setdefault(owner, {"balance": 1500, "in_jail": False})
        h_lvl = s_info["house_level"] # 0 to 4
        rent_amt = s_info["rent"][min(h_lvl, 4)]
        
        st.write(f"🏢 Улица: **{s_info['name']}** | Владелец: **{owner}** | Уровень дома: **{h_lvl+1}** | Рента к оплате: **{rent_amt} ₽**")
        
        payer_bal = st.session_state.players[payer]["balance"]
        
        # Check if global "Опасный зверь" effect is active
        is_dangerous_beast = False
        if st.session_state.get("dangerous_beast_global_turns", 0) > 0:
            is_dangerous_beast = True
            rent_amt = s_info["rent"][0]
            st.info(f"🐾 Действует глобальный эффект «Опасный зверь»: рента пересчитана по 1 уровню ({rent_amt} ₽). Осталось зарядов в игре: {st.session_state['dangerous_beast_global_turns']}")

        if payer_bal >= rent_amt:
            if st.button("💳 Подтвердить выплату ренты"):
                save_state()
                st.session_state.players[payer]["balance"] -= rent_amt
                st.session_state.players[owner]["balance"] += rent_amt
                
                if is_dangerous_beast:
                    st.session_state["dangerous_beast_global_turns"] -= 1
                
                if s_info["house_level"] < 4:
                    s_info["house_level"] += 1
                    
                msg = f"💸 {payer} заплатил ренту {rent_amt} ₽ игроку {owner} за '{s_info['name']}'. (Уровень дома вырос до {s_info['house_level']+1})."
                if is_dangerous_beast:
                    msg += " [Опасный зверь: рента по 1 уровню]"
                st.session_state.history.insert(0, msg)
                save_game_to_disk()
                st.success(msg)
                st.rerun()
        else:
            deficit = rent_amt - payer_bal
            st.error(f"⚠️ У игрока {payer} не хватает средств! Дефицит: {deficit} ₽. Требуется передача имущества кредитору!")
            
            payer_properties = [k for k, v in st.session_state.streets.items() if v["owner"] == payer]
            if payer_properties:
                props_to_sell = st.multiselect(
                    "Выберите улицы для передачи кредитору в счет погашения долга (можно выбрать несколько):",
                    options=payer_properties,
                    format_func=lambda x: f"#{x} {COLOR_EMOJIS.get(st.session_state.streets[x]['color'], '⬜')} {st.session_state.streets[x]['name']} (Номинал: {st.session_state.streets[x]['price']} ₽)"
                )
                
                if props_to_sell:
                    total_prop_val = sum(st.session_state.streets[p]["price"] for p in props_to_sell)
                    total_available = payer_bal + total_prop_val
                    st.write(f"📊 Баланс: **{payer_bal} ₽** + Выбранные улицы ({len(props_to_sell)} шт.): **{total_prop_val} ₽** = Итого: **{total_available} ₽** (Требуется: {rent_amt} ₽)")
                    
                    if st.button("🤝 Передать выбранные улицы кредитору и погасить ренту"):
                        save_state()
                        street_names_transferred = []
                        for p in props_to_sell:
                            st.session_state.streets[p]["owner"] = owner
                            street_names_transferred.append(st.session_state.streets[p]["name"])
                        
                        st.session_state.players[payer]["balance"] += total_prop_val
                        
                        if st.session_state.players[payer]["balance"] >= rent_amt:
                            st.session_state.players[payer]["balance"] -= rent_amt
                            st.session_state.players[owner]["balance"] += rent_amt
                            
                            if is_dangerous_beast:
                                st.session_state["dangerous_beast_global_turns"] -= 1
                                
                            if s_info["house_level"] < 4:
                                s_info["house_level"] += 1
                                
                            msg = f"🤝 {payer} передал улицы ({', '.join(street_names_transferred)}) на сумму {total_prop_val} ₽ игроку {owner} и погасил ренту {rent_amt} ₽."
                            if is_dangerous_beast:
                                msg += " [Опасный зверь: рента по 1 уровню]"
                            st.session_state.history.insert(0, msg)
                            save_game_to_disk()
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error("Даже после передачи выбранных улиц средств недостаточно! Выберите больше улиц или объявите банкротство.")
                else:
                    st.info("Выберите хотя бы одну улицу для погашения долга.")
                
                if st.button("🏳️ Объявить игрока банкротом"):
                    save_state()
                    msg = f"🏳️ {payer} объявлен банкротом (не смог выплатить ренту {rent_amt} ₽ игроку {owner})."
                    st.session_state.history.insert(0, msg)
                    save_game_to_disk()
                    st.error(msg)
                    st.rerun()
            else:
                st.error(f"У игрока {payer} нет имущества для передачи! Игрок ОБАНКРОТИЛСЯ.")
                if st.button("🏳️ Подтвердить банкротство"):
                    save_state()
                    msg = f"🏳️ {payer} обанкротился (нет средств и нет имущества)."
                    st.session_state.history.insert(0, msg)
                    save_game_to_disk()
                    st.error(msg)
                    st.rerun()
    else:
        st.info("Нет чужих улиц для оплаты ренты.")

# 3. GO BONUS
elif action == "🏁 Проход (+200)":
    st.subheader("🏁 Получение бонуса за проход «ВПЕРЕД»")
    active_p = select_player("go")
    if st.button("💵 Начислить +200 ₽"):
        save_state()
        st.session_state.players[active_p]["balance"] += 200
        msg = f"🏁 {active_p} получил 200 ₽ за проход через «ВПЕРЕД»."
        st.session_state.history.insert(0, msg)
        save_game_to_disk()
        st.success(msg)
        st.rerun()

# 4. TELEPORT (LOCATION CELL)
elif action == "🛸 Телепорт (Расположение)":
    st.subheader("🛸 Телепортация (Стоимость: 100 ₽)")
    active_p = select_player("tele")
    
    all_streets = list(st.session_state.streets.keys())
    target_s = st.selectbox(
        "Куда телепортироваться?",
        options=all_streets,
        format_func=lambda x: f"#{x} {COLOR_EMOJIS.get(st.session_state.streets[x]['color'], '⬜')} {st.session_state.streets[x]['name']} (Владелец: {st.session_state.streets[x]['owner']})"
    )
    
    if st.button("🛸 Телепортироваться (-100 ₽)"):
        if st.session_state.players[active_p]["balance"] >= 100:
            save_state()
            st.session_state.players[active_p]["balance"] -= 100
            s_info = st.session_state.streets[target_s]
            
            msg = f"🛸 {active_p} заплатил 100 ₽ и телепортировался на '{s_info['name']}'."
            st.session_state.history.insert(0, msg)
            save_game_to_disk()
            st.success(msg)
            st.rerun()
        else:
            st.error("Недостаточно средств (нужно 100 ₽) для телепорта!")

# 5. PRISON
elif action == "🚨 Тюрьма":
    st.subheader("🚨 Управление тюрьмой")
    p_jail = select_player("jail")
    
    jail_action = st.radio("Действие:", ["Отправить в тюрьму", "Освободить (Залог 100 ₽)", "Освободить (Бросил дубль)"])
    if st.button("Выполнить"):
        save_state()
        if jail_action == "Отправить в тюрьму":
            st.session_state.players[p_jail]["in_jail"] = True
            msg = f"🚨 {p_jail} отправлен в тюрьму."
        elif jail_action == "Освободить (Залог 100 ₽)":
            if st.session_state.players[p_jail]["balance"] >= 100:
                st.session_state.players[p_jail]["balance"] -= 100
                st.session_state.players[p_jail]["in_jail"] = False
                msg = f"🔓 {p_jail} заплатил залог 100 ₽ и вышел из тюрьмы."
            else:
                st.error("Недостаточно средств для залога!")
                msg = None
        else:
            st.session_state.players[p_jail]["in_jail"] = False
            msg = f"🔓 {p_jail} выбросил дубль и вышел из тюрьмы."
            
        if msg:
            st.session_state.history.insert(0, msg)
            save_game_to_disk()
            st.success(msg)
            st.rerun()

# 6. EVENT CARDS
elif action == "🃏 Событие":
    st.subheader("🃏 Карточки событий (Электронный терминал)")
    card_p = select_player("card")
    
    all_events = [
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
    
    event_card = st.selectbox("Выберите карточку события:", all_events)
    
    # 1. Property Swap ("Спор" / "Дом с привидениями")
    if event_card in ["Спор (Обмен карточкой собственности с игроком)", "Дом с привидениями (Обмен карточкой собственности с игроком)"]:
        st.markdown("🔄 **Меню обмена собственностью:**")
        other_players = [p for p in players_list if p != card_p]
        if other_players:
            partner = st.selectbox("С кем меняемся?", options=other_players)
            
            p1_streets = {k: v for k, v in st.session_state.streets.items() if v["owner"] == card_p}
            p2_streets = {k: v for k, v in st.session_state.streets.items() if v["owner"] == partner}
            
            if p1_streets and p2_streets:
                s1 = st.selectbox(
                    f"Какую улицу отдает {card_p}?", 
                    options=list(p1_streets.keys()),
                    format_func=lambda x: f"#{x} {COLOR_EMOJIS.get(p1_streets[x]['color'], '⬜')} {p1_streets[x]['name']}"
                )
                s2 = st.selectbox(
                    f"Какую улицу отдает {partner}?", 
                    options=list(p2_streets.keys()),
                    format_func=lambda x: f"#{x} {COLOR_EMOJIS.get(p2_streets[x]['color'], '⬜')} {p2_streets[x]['name']}"
                )
                
                if st.button("🔄 Выполнить обмен улицами"):
                    save_state()
                    st.session_state.streets[s1]["owner"] = partner
                    st.session_state.streets[s2]["owner"] = card_p
                    
                    msg = f"🔄 {card_p} и {partner} обменялись по карте '{event_card}': {card_p} отдал '{st.session_state.streets[s2]['name']}', а получил '{st.session_state.streets[s1]['name']}'."
                    st.session_state.history.insert(0, msg)
                    save_game_to_disk()
                    st.success(msg)
                    st.rerun()
            else:
                st.info("У одного из игроков нет улиц для обмена.")
        else:
            st.info("В игре нет других игроков для обмена.")

    # 2. Dual Investor / Reward ("Новый инвестор" / "Заслуженная награда" -> both get +200)
    elif event_card in ["Заслуженная награда (Получить по 200 с игроком)", "Новый инвестор (Получить по 200 с игроком)"]:
        st.markdown("💰 **Выбор второго участника для получения по 200 ₽ от Банка:**")
        other_players = [p for p in players_list if p != card_p]
        if other_players:
            partner2 = st.selectbox("С каким игроком получаем бонус?", options=other_players)
            if st.button("💵 Выдать по 200 ₽ обоим"):
                save_state()
                st.session_state.players[card_p]["balance"] += 200
                st.session_state.players.setdefault(partner2, {"balance": 1500, "in_jail": False})
                st.session_state.players[partner2]["balance"] += 200
                msg = f"💰 Карта '{event_card}': {card_p} и {partner2} получили по 200 ₽ от Банка!"
                st.session_state.history.insert(0, msg)
                save_game_to_disk()
                st.success(msg)
                st.rerun()
        else:
            st.info("Нет других игроков в игре.")

    # 3. Art Piece (Jump rent to 5th level / index 4)
    elif "Произведение искусства" in event_card:
        st.markdown("🎨 **Выберите вашу улицу для поднятия ренты до 5-го уровня:**")
        p_streets = {k: v for k, v in st.session_state.streets.items() if v["owner"] == card_p}
        if p_streets:
            target_str = st.selectbox("Улица:", options=list(p_streets.keys()), format_func=lambda x: f"#{x} {COLOR_EMOJIS.get(p_streets[x]['color'], '⬜')} {p_streets[x]['name']}")
            if st.button("🚀 Поднять ренту до 5 уровня"):
                save_state()
                st.session_state.streets[target_str]["house_level"] = 4
                msg = f"🎨 {card_p} применил 'Произведение искусства': рента улицы '{st.session_state.streets[target_str]['name']}' поднята до 5-го уровня!"
                st.session_state.history.insert(0, msg)
                save_game_to_disk()
                st.success(msg)
                st.rerun()
        else:
            st.info("У этого игрока нет улиц.")

    # 4. New Video Cameras (Send another player to jail)
    elif "Новые видеокамеры" in event_card:
        st.markdown("🚨 **Выберите игрока, которого нужно отправить в тюрьму:**")
        other_players = [p for p in players_list if p != card_p]
        if other_players:
            jail_target = st.selectbox("Кого отправить в тюрьму?", options=other_players)
            if st.button("🚨 Отправить в тюрьму"):
                save_state()
                st.session_state.players.setdefault(jail_target, {"balance": 1500, "in_jail": False})
                st.session_state.players[jail_target]["in_jail"] = True
                msg = f"🚨 {card_p} применил 'Новые видеокамеры' и отправил игрока {jail_target} в тюрьму!"
                st.session_state.history.insert(0, msg)
                save_game_to_disk()
                st.success(msg)
                st.rerun()
        else:
            st.info("Нет других игроков.")

    # 5. Rent reduction to minimum ("Недовольные жильцы", "Дом снесен", "Проливной дождь")
    elif "рента до минимума" in event_card.lower() or "снесен" in event_card or "дождь" in event_card:
        st.markdown("📉 **Выберите улицу, чья рента снижается до 1-го уровня:**")
        all_owned = {k: v for k, v in st.session_state.streets.items() if v["owner"] != "Банк"}
        if all_owned:
            down_str = st.selectbox("Улица:", options=list(all_owned.keys()), format_func=lambda x: f"#{x} {COLOR_EMOJIS.get(all_owned[x]['color'], '⬜')} {all_owned[x]['name']} (Владелец: {all_owned[x]['owner']})")
            if st.button("📉 Снизить ренту до минимума"):
                save_state()
                st.session_state.streets[down_str]["house_level"] = 0
                msg = f"📉 Карта '{event_card}': рента улицы '{st.session_state.streets[down_str]['name']}' снижена до 1-го уровня."
                st.session_state.history.insert(0, msg)
                save_game_to_disk()
                st.success(msg)
                st.rerun()
        else:
            st.info("Нет купленных улиц.")

    # 6. Rent increase for color group ("Развитие инфраструктуры", "Снижение преступности", "Престижный район")
    elif "рента группы +1" in event_card.lower():
        st.markdown("📈 **Выберите цветную группу улиц для повышения ренты на 1 уровень (+1):**")
        colors = list(set([v["color"] for v in st.session_state.streets.values()]))
        chosen_color = st.selectbox("Цветовая группа:", options=colors, format_func=lambda x: f"{COLOR_EMOJIS.get(x, '⬜')} {x}")
        if st.button("📈 Повысить ренту группы"):
            save_state()
            upgraded = []
            for s_id, s_data in st.session_state.streets.items():
                if s_data["color"] == chosen_color and s_data["owner"] != "Банк" and s_data["house_level"] < 4:
                    s_data["house_level"] += 1
                    upgraded.append(s_data["name"])
            msg = f"📈 Карта '{event_card}': рента группы '{chosen_color}' повышена на 1 уровень для улиц: {', '.join(upgraded) if upgraded else 'нет владельцев'}."
            st.session_state.history.insert(0, msg)
            save_game_to_disk()
            st.success(msg)
            st.rerun()

    # 7. Rent decrease for color group ("Внезапный ураган")
    elif "Внезапный ураган" in event_card:
        st.markdown("📉 **Выберите цветную группу улиц для понижения ренты на 1 уровень (-1):**")
        colors = list(set([v["color"] for v in st.session_state.streets.values()]))
        chosen_color = st.selectbox("Цветовая группа:", options=colors, format_func=lambda x: f"{COLOR_EMOJIS.get(x, '⬜')} {x}", key="ev_uragan_color")
        if st.button("📉 Понизить ренту группы", key="btn_uragan"):
            save_state()
            downgraded = []
            for s_id, s_data in st.session_state.streets.items():
                if s_data["color"] == chosen_color and s_data["owner"] != "Банк" and s_data["house_level"] > 0:
                    s_data["house_level"] -= 1
                    downgraded.append(s_data["name"])
            msg = f"📉 Карта '{event_card}': рента группы '{chosen_color}' снижена на 1 уровень для улиц: {', '.join(downgraded) if downgraded else 'нет подходящих улиц'}."
            st.session_state.history.insert(0, msg)
            save_game_to_disk()
            st.success(msg)
            st.rerun()

    # 8. Rent adjustment by board side ("Фу! Ну и запах!", "Прокатись с ветерком!")
    elif any(k in event_card for k in ["Фу! Ну и запах!", "Прокатись с ветерком!"]):
        is_plus = "Прокатись с ветерком!" in event_card
        st.markdown(f"🧭 **Выберите сторону поля ({'+1' if is_plus else '-1'} уровень ренты):**")
        sides = {
            "1-5 улицы (Мясницкая — Знаменка)": list(range(1, 6)),
            "6-11 улицы (Петровка — Гагарина площадь)": list(range(6, 12)),
            "12-17 улицы (Варварка — Смоленская площадь)": list(range(12, 18)),
            "18-22 улицы (Бронная — Охотный ряд улица)": list(range(18, 23))
        }
        chosen_side_name = st.selectbox("Сторона поля:", options=list(sides.keys()), key=f"side_{event_card}")
        target_street_ids = sides[chosen_side_name]
        
        if st.button(f"{'📈 Повысить' if is_plus else '📉 Понизить'} ренту стороны поля", key=f"btn_side_{event_card}"):
            save_state()
            affected = []
            for s_id in target_street_ids:
                if s_id in st.session_state.streets:
                    s_data = st.session_state.streets[s_id]
                    if s_data["owner"] != "Банк":
                        if is_plus:
                            if s_data["house_level"] < 4:
                                s_data["house_level"] += 1
                                affected.append(s_data["name"])
                        else:
                            if s_data["house_level"] > 0:
                                s_data["house_level"] -= 1
                                affected.append(s_data["name"])
                            
            action_word = "повышена" if is_plus else "снижена"
            msg = f"🧭 Карта '{event_card}': рента для стороны '{chosen_side_name}' {action_word} для улиц: {', '.join(affected) if affected else 'нет занятых улиц'}."
            st.session_state.history.insert(0, msg)
            save_game_to_disk()
            st.success(msg)
            st.rerun()

    # 9. Dual rent effect for player (+1) and neighbors/opponents (-1) ("Под защитой", "Танцы до утра")
    elif any(k in event_card for k in ["Под защитой", "Танцы до утра"]):
        st.markdown(f"📈📉 **Карта '{event_card}': Повышение вашей ренты (+1) и понижение ренты соседа (-1):**")
        p_streets = {k: v for k, v in st.session_state.streets.items() if v["owner"] == card_p}
        other_streets = {k: v for k, v in st.session_state.streets.items() if v["owner"] != "Банк" and v["owner"] != card_p}
        
        if p_streets and other_streets:
            my_target = st.selectbox("Ваша улица для повышения (+1):", options=list(p_streets.keys()), format_func=lambda x: f"#{x} {COLOR_EMOJIS.get(p_streets[x]['color'], '⬜')} {p_streets[x]['name']} (Ур. {p_streets[x]['house_level']+1})", key=f"my_inc_{event_card}")
            other_target = st.selectbox("Улица соседа (конкурента) для понижения (-1):", options=list(other_streets.keys()), format_func=lambda x: f"#{x} {COLOR_EMOJIS.get(other_streets[x]['color'], '⬜')} {other_streets[x]['name']} ({other_streets[x]['owner']}, Ур. {other_streets[x]['house_level']+1})", key=f"other_dec_{event_card}")
            
            if st.button("✨ Применить эффект (ваша +1, соседа -1)", key=f"btn_dual_{event_card}"):
                save_state()
                if st.session_state.streets[my_target]["house_level"] < 4:
                    st.session_state.streets[my_target]["house_level"] += 1
                if st.session_state.streets[other_target]["house_level"] > 0:
                    st.session_state.streets[other_target]["house_level"] -= 1
                    
                msg = f"🎭 {card_p} применил '{event_card}': рента вашей улицы '{st.session_state.streets[my_target]['name']}' повышена до ур. {st.session_state.streets[my_target]['house_level']+1}, а рента улицы '{st.session_state.streets[other_target]['name']}' ({st.session_state.streets[other_target]['owner']}) снижена до ур. {st.session_state.streets[other_target]['house_level']+1}."
                st.session_state.history.insert(0, msg)
                save_game_to_disk()
                st.success(msg)
                st.rerun()
        else:
            st.info("Нужно, чтобы у вас были свои улицы, а у других игроков — их улицы для понижения ренты.")

    # 10. Single street rent increase ("Быстро растущий город", "Сделка недели", "Выгодное предложение")
    elif any(k in event_card for k in ["Быстро растущий город", "Сделка недели", "Выгодное предложение"]):
        st.markdown(f"📈 **Карта '{event_card}': Выберите вашу улицу для повышения ренты на 1 уровень (+1):**")
        p_streets = {k: v for k, v in st.session_state.streets.items() if v["owner"] == card_p}
        if p_streets:
            target_str = st.selectbox("Улица:", options=list(p_streets.keys()), format_func=lambda x: f"#{x} {COLOR_EMOJIS.get(p_streets[x]['color'], '⬜')} {p_streets[x]['name']} (Уровень: {p_streets[x]['house_level']+1})", key=f"ev_inc_{event_card}")
            if st.button("📈 Повысить ренту улицы", key=f"btn_inc_{event_card}"):
                save_state()
                if st.session_state.streets[target_str]["house_level"] < 4:
                    st.session_state.streets[target_str]["house_level"] += 1
                msg = f"📈 {card_p} применил '{event_card}': рента улицы '{st.session_state.streets[target_str]['name']}' повышена на 1 уровень (теперь уровень {st.session_state.streets[target_str]['house_level']+1})."
                st.session_state.history.insert(0, msg)
                save_game_to_disk()
                st.success(msg)
                st.rerun()
        else:
            st.info("У этого игрока нет улиц для повышения ренты.")

    # 10. Dangerous beast ("Опасный зверь")
    elif "Опасный зверь" in event_card:
        if st.button("🐾 Применить «Опасный зверь»", key="btn_danger"):
            save_state()
            st.session_state["dangerous_beast_global_turns"] = 2
            msg = f"🃏 {card_p} применил карту: '{event_card}'. ВНИМАНИЕ: Следующие 2 платежа ренты в игре (для любого игрока) будут рассчитываться по 1 уровню!"
            st.session_state.history.insert(0, msg)
            save_game_to_disk()
            st.success(msg)
            st.rerun()

    # General event cards (Road Tax, Railway closed, etc.)
    else:
        if "Дорожный налог" in event_card:
            count = len([s for s in st.session_state.streets.values() if s["owner"] == card_p])
            tax_total = count * 50
            payer_bal = st.session_state.players[card_p]["balance"]
            
            if payer_bal >= tax_total:
                if st.button("🎯 Применить событие"):
                    save_state()
                    st.session_state.players[card_p]["balance"] -= tax_total
                    msg = f"🃏 {card_p} применил карту: '{event_card}'. Списан дорожный налог: {tax_total} ₽ ({count} объектов по 50 ₽)."
                    st.session_state.history.insert(0, msg)
                    save_game_to_disk()
                    st.success(msg)
                    st.rerun()
            else:
                deficit = tax_total - payer_bal
                st.error(f"⚠️ У игрока {card_p} не хватает средств для уплаты дорожного налога! Требуется: {tax_total} ₽, Баланс: {payer_bal} ₽. Дефицит: {deficit} ₽. Требуется возврат имущества в Банк!")
                
                payer_properties = [k for k, v in st.session_state.streets.items() if v["owner"] == card_p]
                if payer_properties:
                    props_to_return = st.multiselect(
                        "Выберите улицы для возврата в Банк в счет погашения налога (можно выбрать несколько):",
                        options=payer_properties,
                        format_func=lambda x: f"#{x} {COLOR_EMOJIS.get(st.session_state.streets[x]['color'], '⬜')} {st.session_state.streets[x]['name']} (Номинал: {st.session_state.streets[x]['price']} ₽)",
                        key="tax_return_props"
                    )
                    
                    if props_to_return:
                        total_prop_val = sum(st.session_state.streets[p]["price"] for p in props_to_return)
                        total_available = payer_bal + total_prop_val
                        st.write(f"📊 Баланс: **{payer_bal} ₽** + Выбранные улицы ({len(props_to_return)} шт.): **{total_prop_val} ₽** = Итого: **{total_available} ₽** (Требуется: {tax_total} ₽)")
                        
                        if st.button("🏦 Вернуть выбранные улицы в Банк и уплатить налог"):
                            save_state()
                            street_names_returned = []
                            for p in props_to_return:
                                st.session_state.streets[p]["owner"] = "Банк"
                                st.session_state.streets[p]["house_level"] = 0
                                street_names_returned.append(st.session_state.streets[p]["name"])
                            
                            st.session_state.players[card_p]["balance"] += total_prop_val
                            
                            if st.session_state.players[card_p]["balance"] >= tax_total:
                                st.session_state.players[card_p]["balance"] -= tax_total
                                msg = f"🏦 {card_p} вернул улицы ({', '.join(street_names_returned)}) в Банк на сумму {total_prop_val} ₽ и уплатил дорожный налог {tax_total} ₽."
                                st.session_state.history.insert(0, msg)
                                save_game_to_disk()
                                st.success(msg)
                                st.rerun()
                            else:
                                st.error("Даже после возврата выбранных улиц средств недостаточно! Выберите больше улиц или объявите банкротство.")
                    else:
                        st.info("Выберите хотя бы одну улицу для возврата в Банк.")
                    
                    if st.button("🏳️ Объявить игрока банкротом (возврат всего имущества в Банк)"):
                        save_state()
                        returned_all = []
                        for p in payer_properties:
                            st.session_state.streets[p]["owner"] = "Банк"
                            st.session_state.streets[p]["house_level"] = 0
                            returned_all.append(st.session_state.streets[p]["name"])
                        msg = f"🏳️ {card_p} объявлен банкротом (не смог уплатить дорожный налог {tax_total} ₽). Все улицы ({', '.join(returned_all) if returned_all else 'нет улиц'}) возвращены в Банк."
                        st.session_state.history.insert(0, msg)
                        save_game_to_disk()
                        st.error(msg)
                        st.rerun()
                else:
                    st.error(f"У игрока {card_p} нет имущества для возврата в Банк! Игрок ОБАНКРОТИЛСЯ.")
                    if st.button("🏳️ Подтвердить банкротство"):
                        save_state()
                        msg = f"🏳️ {card_p} обанкротился при уплате дорожного налога {tax_total} ₽ (нет средств и нет имущества)."
                        st.session_state.history.insert(0, msg)
                        save_game_to_disk()
                        st.error(msg)
                        st.rerun()
        else:
            if st.button("🎯 Применить событие"):
                save_state()
                msg = f"🃏 {card_p} применил карту: '{event_card}'."
                if "Ж/д проезд закрыт" in event_card:
                    msg += " Все игроки перемещены на Бесплатную парковку."
                st.session_state.history.insert(0, msg)
                save_game_to_disk()
                st.success(msg)
                st.rerun()

# 7. DIRECT TRANSFER / DEAL
elif action == "💸 Перевод / Сделка":
    st.subheader("💸 Прямой перевод между игроками")
    st.write("👤 **От кого:**")
    sender = select_player("tr_send")
    st.write("👤 **Кому:**")
    receiver = select_player("tr_recv")
    
    if sender == receiver:
        st.warning("Отправитель и получатель не могут быть одним лицом!")
    else:
        amt = st.number_input("Сумма (₽)", min_value=1, value=100, step=50)
        desc = st.text_input("Назначение", "Договор / Сделка")
        
        if st.button("Выполнить перевод"):
            if st.session_state.players[sender]["balance"] >= amt:
                save_state()
                st.session_state.players[sender]["balance"] -= amt
                st.session_state.players[receiver]["balance"] += amt
                msg = f"💸 {sender} перевел {amt} ₽ -> {receiver} ({desc})."
                st.session_state.history.insert(0, msg)
                save_game_to_disk()
                st.success(msg)
                st.rerun()
            else:
                st.error("У отправителя недостаточно средств!")

st.markdown("---")

# --- STATISTICS SECTION (with Color Emojis) ---
st.subheader("📊 СТАТИСТИКА (Имущество игроков)")
for p_name in players_list:
    st.session_state.players.setdefault(p_name, {"balance": 1500, "in_jail": False})
    p_data = st.session_state.players[p_name]
    p_streets = [s for s in st.session_state.streets.values() if s["owner"] == p_name]
    
    st.markdown(f"👤 **{p_name}** (Баланс: **{p_data['balance']} ₽** {'| В тюрьме 🚨' if p_data['in_jail'] else ''})")
    if p_streets:
        for s in p_streets:
            emoji = COLOR_EMOJIS.get(s["color"], "⬜")
            st.text(f"    • {emoji} #{list(st.session_state.streets.keys())[list(st.session_state.streets.values()).index(s)]} {s['name']} — Уровень ренты: {s['house_level']+1}")
    else:
        st.text("    • Нет улиц в собственности")
    st.markdown("")

st.markdown("---")

# --- TRANSACTION LOG ---
st.subheader("📜 Лог событий")
if st.session_state.history:
    for h in st.session_state.history[:15]:
        st.text(h)
else:
    st.info("История пуста. Начните игру!")
