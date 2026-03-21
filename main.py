import pygame
import tkinter as tk
from tkinter import *
from tkinter import ttk
import os
from PIL import Image, ImageTk
import random
import json
from datetime import datetime
import platform
import subprocess
import cv2
import numpy as np
import threading
import ctypes
import time
import sys
import signal
import final_boss

# ---------- ФУНКЦИИ ДЛЯ КОРРЕКТНОЙ РАБОТЫ В EXE ----------
def get_base_path():
    """Путь к папке с исполняемым файлом (для данных пользователя)"""
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    else:
        return os.path.dirname(os.path.abspath(__file__))

def get_resource_path(relative_path):
    """Путь к ресурсам внутри EXE (папка source)"""
    if getattr(sys, 'frozen', False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)

def get_data_path(filename):
    """Путь к файлам данных (data.txt, chats.json)"""
    return os.path.join(get_base_path(), filename)

# Пути к файлам данных
DATA_FILE = get_data_path("data.txt")
CHATS_FILE = get_data_path("chats.json")

# Предотвращаем множественный запуск
lock_file = os.path.join(get_base_path(), 'max.lock')
try:
    with open(lock_file, 'x') as f:
        f.write(str(os.getpid()))
except FileExistsError:
    print("Программа уже запущена!")
    sys.exit(0)

contacts = []
dynamic_contacts = []
messages_history = {}
current_chat = None
current_username = ""
filtered_contacts = []

header = None
messages_frame = None
message_entry = None
messages_canvas = None
right_frame = None
contacts_frame = None
thumbnail_cache = {}
search_var = None

scream_shown = False
scary_mode_active = False
app_running = True
group_message_id = None
is_game_running = False

pygame.mixer.init()

# ---------- ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ----------
def open_file(filepath):
    try:
        if platform.system() == 'Windows':
            os.startfile(filepath)
        elif platform.system() == 'Darwin':
            subprocess.call(['open', filepath])
        else:
            subprocess.call(['xdg-open', filepath])
    except Exception as e:
        print(f"Не удалось открыть файл: {e}")

def get_video_thumbnail(video_path, size=(200, 150)):
    cache_key = video_path + str(size)
    if cache_key in thumbnail_cache:
        return thumbnail_cache[cache_key]
    try:
        cap = cv2.VideoCapture(video_path)
        ret, frame = cap.read()
        cap.release()
        if ret:
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pil_image = Image.fromarray(frame_rgb)
            pil_image.thumbnail(size, Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(pil_image)
            thumbnail_cache[cache_key] = photo
            return photo
    except Exception as e:
        print(f"Ошибка извлечения кадра: {e}")
    return None

def get_video_duration(video_path):
    try:
        cap = cv2.VideoCapture(video_path)
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        cap.release()
        if fps > 0:
            return frame_count / fps
    except:
        pass
    return 5.0

def get_random_photo():
    photo_dir = get_resource_path(os.path.join('source', 'image', 'funny'))
    if os.path.exists(photo_dir):
        photos = [f for f in os.listdir(photo_dir) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
        if photos:
            return os.path.join(photo_dir, random.choice(photos))
    return None

def get_random_video():
    video_dir = get_resource_path(os.path.join('source', 'video', 'funny'))
    if os.path.exists(video_dir):
        videos = [os.path.join(video_dir, f"{i}.mp4") for i in range(1, 18) if os.path.exists(os.path.join(video_dir, f"{i}.mp4"))]
        if videos:
            return random.choice(videos)
    return None

def play_click_sound():
    try:
        sound_path = get_resource_path(os.path.join('source', 'sound', 'p1.mp3'))
        if os.path.exists(sound_path):
            pygame.mixer.Sound(sound_path).play()
    except:
        pass

def play_notification_sound():
    try:
        sound_path = get_resource_path(os.path.join('source', 'sound', 'p4.mp3'))
        if os.path.exists(sound_path):
            pygame.mixer.Sound(sound_path).play()
    except:
        pass

def play_sound(filename, loop=False):
    try:
        path = get_resource_path(os.path.join('source', 'sound', filename))
        if loop:
            pygame.mixer.music.load(path)
            pygame.mixer.music.play(-1)
        else:
            sound = pygame.mixer.Sound(path)
            sound.play()
    except Exception as e:
        print(f"Ошибка воспроизведения {filename}: {e}")

# ---------- РАБОТА С ПОЛЬЗОВАТЕЛЯМИ ----------
def save_user(login, password):
    with open(DATA_FILE, "a", encoding="utf-8") as f:
        f.write(f"{login}:{password}\n")

def check_user(login, password):
    if not os.path.exists(DATA_FILE):
        return False
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        for line in f:
            saved_login, saved_pass = line.strip().split(":")
            if login == saved_login and password == saved_pass:
                return True
    return False

def get_all_users():
    users = []
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            for line in f:
                login, _ = line.strip().split(":")
                users.append(login)
    return users

# ---------- РАБОТА С ЧАТАМИ ----------
def load_chats():
    global messages_history
    if os.path.exists(CHATS_FILE):
        try:
            with open(CHATS_FILE, "r", encoding="utf-8") as f:
                messages_history = json.load(f)
        except:
            messages_history = {}
    else:
        messages_history = {}

def save_chats():
    if scary_mode_active:
        return
    history_to_save = {}
    for username, user_chats in messages_history.items():
        history_to_save[username] = {}
        for chat_name, messages in user_chats.items():
            history_to_save[username][chat_name] = []
            for msg in messages:
                msg_copy = msg.copy()
                if 'thumbnail' in msg_copy:
                    del msg_copy['thumbnail']
                history_to_save[username][chat_name].append(msg_copy)
    with open(CHATS_FILE, "w", encoding="utf-8") as f:
        json.dump(history_to_save, f, ensure_ascii=False, indent=2)

def init_user_chats(username):
    if username not in messages_history:
        messages_history[username] = {}
        for contact in contacts:
            messages_history[username][contact['name']] = []
            if contact['type'] == 'user' and 'phrases' in contact:
                msg = random.choice(contact['phrases'])
                messages_history[username][contact['name']].append({
                    'sender': contact['name'],
                    'type': 'text',
                    'text': msg,
                    'timestamp': datetime.now().isoformat()
                })
        save_chats()

# ---------- ГРАДИЕНТ И КНОПКИ ----------
def draw_gradient(canvas):
    canvas.delete("all")
    width = canvas.winfo_width()
    height = canvas.winfo_height()
    if width <= 1 or height <= 1:
        return
    for i in range(width):
        r = int(138 + (0 - 138) * (i / width))
        g = int(43 + (191 - 43) * (i / width))
        b = int(226 + (255 - 226) * (i / width))
        color = f"#{r:02x}{g:02x}{b:02x}"
        canvas.create_line(i, 0, i, height, fill=color)

def styled_button(parent, text, command):
    bg_color = "#5b2be2"
    active_bg = "#00bfff"
    if scary_mode_active:
        bg_color = "#8b0000"
        active_bg = "#b30000"
    return Button(
        parent, text=text,
        command=lambda: [play_click_sound(), command()],
        font=("Arial", 14, "bold"),
        fg="white", bg=bg_color, activebackground=active_bg,
        bd=0, padx=20, pady=10, cursor="hand2"
    )

# ---------- ЗАГРУЗКА КОНТАКТОВ ----------
def load_contacts():
    global contacts
    contacts = []
    base_dir = get_resource_path('')  # корень ресурсов

    contacts.append({
        'name': 'MAX',
        'avatar_path': os.path.join(base_dir, 'source', 'image', 'max', 'Max_logo_2.png'),
        'type': 'user',
        'phrases': ['Добро пожаловать в MAX!', 'Приветствую тебя!', 'Как дела?']
    })
    contacts.append({
        'name': 'друн',
        'avatar_path': os.path.join(base_dir, 'source', 'image', 'avatars', '1', 'drun.jpg'),
        'type': 'user',
        'phrases': ['бем-бем-бем', 'да да нет нет да будит свет',
                    'Я уже красный. Культурно не получится', 'Маленький вкусненький малышочек']
    })
    contacts.append({
        'name': 'ч',
        'avatar_path': os.path.join(base_dir, 'source', 'image', 'avatars', '1', 'ch.jpg'),
        'type': 'user',
        'phrases': ['Плаки-плаки или нормалдаки', 'Танцуем все', 'Омайгад', 'салатик бурмалдатик']
    })
    contacts.append({
        'name': 'Артур',
        'avatar_path': os.path.join(base_dir, 'source', 'image', 'avatars', '1', 'artur.jpg'),
        'type': 'user',
        'phrases': ['что начинается на M и заканчивается на E?', "restart"]
    })
    contacts.append({
        'name': 'кот',
        'avatar_path': os.path.join(base_dir, 'source', 'image', 'avatars', '1', 'kot.jpg'),
        'type': 'user',
        'phrases': ['мяу']
    })
    contacts.append({
        'name': 'Навальный',
        'avatar_path': os.path.join(base_dir, 'source', 'image', 'avatars', '1', 'navalniy.jpg'),
        'type': 'user',
        'phrases': ['привет это навальный я перешёл в макс']
    })

    group = {
        'name': '4а',
        'avatar_path': os.path.join(base_dir, 'source', 'image', 'avatars', '1', '4a.jpg'),
        'type': 'group',
        'members': []
    }
    student_names = ["Алексей", "Мария", "Дмитрий", "Анна", "Сергей", "Елена", "Павел", "Ольга"]
    for i, name in enumerate(student_names):
        group['members'].append({
            'name': name,
            'avatar_path': os.path.join(base_dir, 'source', 'image', 'avatars', '1', f'{i+1}.jpg'),
            'type': 'student'
        })
    group['members'].append({
        'name': 'Училка',
        'avatar_path': os.path.join(base_dir, 'source', 'image', 'avatars', '1', 'uchilka.jpg'),
        'type': 'teacher'
    })
    contacts.append(group)

# ---------- ДИНАМИЧЕСКИЕ КОНТАКТЫ ----------
def add_dynamic_contact(member_info):
    global dynamic_contacts
    for c in dynamic_contacts:
        if c['name'] == member_info['name']:
            return c
    base_dir = get_resource_path('')
    if member_info['type'] == 'teacher':
        teacher_phrases = [
            "Здравствуйте, дети!",
            "Почему не сделали домашнее задание?",
            "Откройте тетради, запишите тему урока",
            "Кто пойдёт к доске?",
            "Не шумите на уроке!",
            "Запишите домашнее задание",
            "Повторите параграф к следующему уроку",
            "Сегодня контрольная работа",
            "Ведите себя прилично",
            "Родителей в школу вызову!"
        ]
        new_contact = {
            'name': member_info['name'],
            'avatar_path': member_info['avatar_path'],
            'type': 'teacher',
            'phrases': teacher_phrases,
            'original_contact': '4а'
        }
    else:
        student_phrases = [
            "Привет! Как дела?",
            "Ты сделал домашку?",
            "Уроки надоели...",
            "Пойдём гулять после школы?",
            "Что сегодня задали?",
            "Контрольная будет сложная",
            "Я вчера весь вечер учился",
            "Списывать дашь?",
            "Учительница сегодня добрая",
            "Перемена! Ура!",
            "Не хочешь в кино?",
            "Какой у тебя любимый предмет?"
        ]
        new_contact = {
            'name': member_info['name'],
            'avatar_path': member_info['avatar_path'],
            'type': 'student',
            'phrases': student_phrases,
            'original_contact': '4а'
        }
    if scary_mode_active:
        apply_scary_to_contact(new_contact)
    dynamic_contacts.append(new_contact)
    if current_username in messages_history:
        if new_contact['name'] not in messages_history[current_username]:
            messages_history[current_username][new_contact['name']] = []
            if 'phrases' in new_contact:
                msg = random.choice(new_contact['phrases'])
                msg_data = {
                    'sender': new_contact['name'],
                    'type': 'text',
                    'text': msg,
                    'timestamp': datetime.now().isoformat()
                }
                messages_history[current_username][new_contact['name']].append(msg_data)
                save_chats()
                if current_chat and current_chat['name'] == new_contact['name']:
                    display_message(msg_data, is_new=False)
    return new_contact

def apply_scary_to_contact(contact):
    base_dir = get_resource_path('')
    if contact['name'] == 'ч':
        contact['avatar_path'] = os.path.join(base_dir, 'source', 'image', 'avatars', '2', 'ch_scam.jpg')
    elif contact['name'] == 'друн':
        contact['avatar_path'] = os.path.join(base_dir, 'source', 'image', 'avatars', '2', 'drun_scam.jpg')
    elif contact['name'] == 'макс' or contact['name'] == 'MAX':
        contact['avatar_path'] = os.path.join(base_dir, 'source', 'image', 'max', 'scam_logo.png')
    elif contact['type'] in ['student', 'teacher']:
        contact['name'] = 'спаси нас'
        contact['avatar_path'] = os.path.join(base_dir, 'source', 'image', 'avatars', '2', '2.jpg')

# ---------- ОБНОВЛЕНИЕ КОНТАКТОВ ----------
def update_contacts_list(filter_text=""):
    for widget in contacts_frame.winfo_children():
        widget.destroy()
    bg_color = "#111111"
    item_bg = "#222222"
    text_color = "white"
    if scary_mode_active:
        bg_color = "#3d0000"
        item_bg = "#6b0000"
        text_color = "#ffcccc"
    contacts_frame.configure(bg=bg_color)
    Label(contacts_frame, text="Аккаунты", fg=text_color, bg=bg_color, font=("Arial", 12)).pack(anchor="w", pady=5)
    all_contacts = contacts + dynamic_contacts
    filter_lower = filter_text.lower()
    filtered = [c for c in all_contacts if filter_text == "" or filter_lower in c['name'].lower()]
    for contact in filtered:
        contact_item = Frame(contacts_frame, bg=item_bg, height=50)
        contact_item.pack(fill="x", pady=2)
        contact_item.bind("<Button-1>", lambda e, c=contact: [play_click_sound(), open_chat(c)])
        try:
            img = Image.open(contact['avatar_path'])
            img = img.resize((40, 40))
            avatar_img = ImageTk.PhotoImage(img)
            lbl = Label(contact_item, image=avatar_img, bg=item_bg)
            lbl.image = avatar_img
            lbl.pack(side="left", padx=5)
            lbl.bind("<Button-1>", lambda e, c=contact: [play_click_sound(), open_chat(c)])
        except:
            lbl = Label(contact_item, text="?", fg=text_color, bg=item_bg, font=("Arial", 14))
            lbl.pack(side="left", padx=5)
            lbl.bind("<Button-1>", lambda e, c=contact: [play_click_sound(), open_chat(c)])
        name_lbl = Label(contact_item, text=contact['name'], fg=text_color, bg=item_bg, font=("Arial", 12))
        name_lbl.pack(side="left", padx=5)
        name_lbl.bind("<Button-1>", lambda e, c=contact: [play_click_sound(), open_chat(c)])

def on_search_change(*args):
    global scary_mode_active
    search_text = search_var.get()
    update_contacts_list(search_text)
    if not scary_mode_active and search_text.strip().lower() == "maxexe":
        play_click_sound()
        activate_scary_mode()

def activate_scary_mode():
    global scary_mode_active, contacts, dynamic_contacts, current_chat, search_var
    try:
        sound_path = get_resource_path(os.path.join('source', 'sound', 'h3.mp3'))
        if os.path.exists(sound_path):
            pygame.mixer.music.load(sound_path)
            pygame.mixer.music.play()
    except:
        pass
    save_chats()
    scary_mode_active = True
    for widget in messages_frame.winfo_children():
        widget.destroy()
    current_chat = None
    for widget in header.winfo_children():
        widget.destroy()
    contacts = [c for c in contacts if c['name'] not in ['Навальный', 'Артур']]
    dynamic_contacts = [c for c in dynamic_contacts if c['name'] not in ['Навальный', 'Артур']]
    base_dir = get_resource_path('')
    for contact in contacts:
        if contact['name'] == 'ч':
            contact['avatar_path'] = os.path.join(base_dir, 'source', 'image', 'avatars', '2', 'ch_scam.jpg')
        elif contact['name'] == 'друн':
            contact['avatar_path'] = os.path.join(base_dir, 'source', 'image', 'avatars', '2', 'drun_scam.jpg')
        elif contact['name'] == 'макс' or contact['name'] == 'MAX':
            contact['avatar_path'] = os.path.join(base_dir, 'source', 'image', 'max', 'scam_logo.png')
        elif contact['name'] == '4а':
            contact['name'] = 'спаси нас'
            contact['avatar_path'] = os.path.join(base_dir, 'source', 'image', 'avatars', '2', '1.jpg')
            for member in contact['members']:
                member['name'] = 'спаси нас'
                member['avatar_path'] = os.path.join(base_dir, 'source', 'image', 'avatars', '2', '2.jpg')
    for contact in dynamic_contacts:
        apply_scary_to_contact(contact)
    left_bg = "#3d0000"
    right_bg = "#5a0000"
    header_bg = "#2a0000"
    input_bg = "#4d0000"
    text_color = "#ffcccc"
    left = contacts_frame.master
    left.configure(bg=left_bg)
    for child in left.winfo_children():
        if isinstance(child, Frame):
            child.configure(bg=left_bg)
    right_frame.configure(bg=right_bg)
    header.configure(bg=header_bg)
    messages_frame.configure(bg=right_bg)
    messages_canvas.configure(bg=right_bg)
    input_frame = message_entry.master
    input_frame.configure(bg=input_bg)
    message_entry.configure(bg="#660000", fg=text_color, insertbackground=text_color)
    send_btn = input_frame.winfo_children()[1]
    send_btn.configure(bg="#8b0000", activebackground="#b30000")
    update_contacts_list(search_var.get())

# ---------- ФУНКЦИЯ ПРИНУДИТЕЛЬНОГО ПОКАЗА СКРИМЕРА ----------
def force_show_screamer(final_close=False):
    scream_window = Toplevel(root)
    scream_window.attributes('-fullscreen', True)
    scream_window.attributes('-topmost', True)
    scream_window.configure(bg='black')

    scream_num = random.randint(1, 6)
    scream_path = get_resource_path(os.path.join('source', 'image', 'scream', f'{scream_num}.jpg'))
    sound_num = random.randint(1, 7)
    sound_path = get_resource_path(os.path.join('source', 'sound', f'h_s{sound_num}.mp3'))

    try:
        img = Image.open(scream_path)
        screen_width = scream_window.winfo_screenwidth()
        screen_height = scream_window.winfo_screenheight()
        img = img.resize((screen_width, screen_height), Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(img)
        label = Label(scream_window, image=photo, bg='black')
        label.image = photo
        label.pack(fill='both', expand=True)
    except Exception as e:
        print(f"Ошибка загрузки скримера: {e}")
        Label(scream_window, text="BOO!", fg="red", bg="black", font=("Arial", 200)).pack(expand=True)

    try:
        pygame.mixer.music.load(sound_path)
        pygame.mixer.music.play()
    except Exception as e:
        print(f"Ошибка воспроизведения звука: {e}")

    def close_and_reset():
        scream_window.destroy()
        if final_close:
            on_closing()

    scream_window.after(3000, close_and_reset)

# ---------- ФУНКЦИЯ ЗВОНКА ----------
def call_contact(contact):
    if contact['type'] == 'group':
        return

    play_click_sound()

    call_win = Toplevel(root)
    call_win.title(f"Звонок {contact['name']}")
    call_win.geometry("300x400")
    call_win.configure(bg="#111111")
    call_win.resizable(False, False)

    call_win.update_idletasks()
    x = (call_win.winfo_screenwidth() - 300) // 2
    y = (call_win.winfo_screenheight() - 400) // 2
    call_win.geometry(f"+{x}+{y}")

    label = Label(call_win, text=f"Идёт звонок {contact['name']}", fg="white", bg="#111111", font=("Arial", 14))
    label.pack(pady=20)

    try:
        img = Image.open(contact['avatar_path'])
        img = img.resize((100, 100))
        avatar_img = ImageTk.PhotoImage(img)
        avatar_label = Label(call_win, image=avatar_img, bg="#111111")
        avatar_label.image = avatar_img
        avatar_label.pack(pady=10)
    except:
        avatar_label = Label(call_win, text="?", fg="white", bg="#111111", font=("Arial", 50))
        avatar_label.pack(pady=10)

    call_active = True

    def hang_up():
        nonlocal call_active
        call_active = False
        pygame.mixer.music.stop()
        pygame.mixer.stop()
        play_sound('p5.mp3')
        call_win.after(2000, call_win.destroy)

    hangup_btn = Button(call_win, text="Сбросить вызов", bg="red", fg="white", font=("Arial", 12), command=hang_up)
    hangup_btn.pack(pady=20)

    play_sound('p2.mp3', loop=True)

    will_answer = True
    if contact['name'] in ['кот', 'Артур']:
        will_answer = False
    elif contact['type'] == 'student' and contact.get('original_contact') == '4а':
        will_answer = False

    if contact['name'] == 'MAX':
        will_answer = True
    if contact['name'] == 'Навальный':
        will_answer = True

    def after_5_seconds():
        if call_active:
            if scary_mode_active and contact['name'] != 'кот':
                pygame.mixer.music.stop()
                pygame.mixer.stop()
                play_sound('p5.mp3')
                call_win.after(2000, call_win.destroy)
                def show_scary_screamer():
                    force_show_screamer(final_close=False)
                root.after(2200, show_scary_screamer)
                return

            if contact['name'] == 'MAX':
                pygame.mixer.music.stop()
                pygame.mixer.stop()
                play_sound('p6.mp3')
                def play_h1():
                    try:
                        h1_path = get_resource_path(os.path.join('source', 'sound', 'h1.mp3'))
                        if os.path.exists(h1_path):
                            sound = pygame.mixer.Sound(h1_path)
                            sound.play()
                            duration = sound.get_length() * 1000
                            def after_h1():
                                play_sound('p5.mp3')
                                call_win.after(2000, call_win.destroy)
                                def show_max_effects():
                                    gif_path = get_resource_path(os.path.join('source', 'gif', 'hello.gif'))
                                    if os.path.exists(gif_path):
                                        open_file(gif_path)
                                    force_show_screamer(final_close=False)
                                root.after(5000, show_max_effects)
                            call_win.after(int(duration), after_h1)
                    except Exception as e:
                        print(f"Ошибка воспроизведения h1.mp3: {e}")
                        play_sound('p5.mp3')
                        call_win.after(2000, call_win.destroy)
                call_win.after(1000, play_h1)

            elif contact['name'] == 'Навальный':
                pygame.mixer.music.stop()
                pygame.mixer.stop()
                play_sound('p6.mp3')
                def play_navalniy_sound():
                    navalniy_sound = get_resource_path(os.path.join('source', 'sound', 'navalniy.mp3'))
                    if os.path.exists(navalniy_sound):
                        try:
                            sound = pygame.mixer.Sound(navalniy_sound)
                            sound.play()
                            duration = sound.get_length() * 1000
                        except:
                            duration = 3000
                            f_num = random.randint(1, 10)
                            f_path = get_resource_path(os.path.join('source', 'sound', f'f{f_num}.mp3'))
                            sound = pygame.mixer.Sound(f_path)
                            sound.play()
                            duration = sound.get_length() * 1000
                    else:
                        f_num = random.randint(1, 10)
                        f_path = get_resource_path(os.path.join('source', 'sound', f'f{f_num}.mp3'))
                        sound = pygame.mixer.Sound(f_path)
                        sound.play()
                        duration = sound.get_length() * 1000

                    def after_sound():
                        play_sound('p5.mp3')
                        call_win.after(2000, call_win.destroy)

                    call_win.after(int(duration), after_sound)

                call_win.after(1000, play_navalniy_sound)
            
            elif contact['name'] == 'Училка':
                pygame.mixer.music.stop()
                pygame.mixer.stop()
                play_sound('p6.mp3')
                def play_teacher_sound():
                    f11_path = get_resource_path(os.path.join('source', 'sound', 'f11.mp3'))
                    try:
                        sound = pygame.mixer.Sound(f11_path)
                        sound.play()
                        duration = sound.get_length() * 1000
                        def after_teacher():
                            play_sound('p5.mp3')
                            call_win.after(2000, call_win.destroy)
                        call_win.after(int(duration), after_teacher)
                    except Exception as e:
                        print(f"Ошибка воспроизведения f11.mp3: {e}")
                        play_sound('p5.mp3')
                        call_win.after(2000, call_win.destroy)
                call_win.after(1000, play_teacher_sound)

            elif will_answer:
                pygame.mixer.music.stop()
                pygame.mixer.stop()
                play_sound('p6.mp3')
                f_num = random.randint(1, 10)
                f_path = get_resource_path(os.path.join('source', 'sound', f'f{f_num}.mp3'))
                def after_f():
                    play_sound('p5.mp3')
                    call_win.after(2000, call_win.destroy)
                try:
                    sound = pygame.mixer.Sound(f_path)
                    sound.play()
                    duration = sound.get_length() * 1000
                    call_win.after(int(duration), after_f)
                except:
                    after_f()
            else:
                pygame.mixer.music.stop()
                pygame.mixer.stop()
                play_sound('p5.mp3')
                call_win.after(2000, call_win.destroy)

    call_win.after(5000, after_5_seconds)
    call_win.protocol("WM_DELETE_WINDOW", hang_up)

# ---------- ЗАПУСК БОССА ----------
def show_ending_window(title, message, is_good_ending=False):
    ending_win = Toplevel(root)
    ending_win.title(title)
    ending_win.geometry("600x400")
    ending_win.configure(bg='black')
    ending_win.resizable(False, False)

    ending_win.update_idletasks()
    x = (ending_win.winfo_screenwidth() - 600) // 2
    y = (ending_win.winfo_screenheight() - 400) // 2
    ending_win.geometry(f"+{x}+{y}")

    label = Label(ending_win, text=message, fg='white', bg='black',
                  font=('Arial', 20, 'bold'), wraplength=550, justify='center')
    label.pack(expand=True, fill='both', padx=20, pady=20)

    def close_ending():
        ending_win.destroy()
        if not is_good_ending:
            if root.winfo_exists():
                root.deiconify()
        global is_game_running
        is_game_running = False

    btn = Button(ending_win, text="Закрыть", command=close_ending,
                 bg='#5b2be2', fg='white', font=('Arial', 12), bd=0, padx=20, pady=10)
    btn.pack(pady=20)

def start_boss_battle_with_message(winning_action, user_text):
    global is_game_running
    if is_game_running:
        return
    print("start_boss_battle_with_message: показываем сообщение MAX, запуск игры через 3 сек")
    if winning_action == 'restart':
        phrases = ["НЕТ НЕТ НЕТ!", "ЧТО ТЫ НАДЕЛАЛ!", "МРАЗЬ!"]
    else:
        phrases = ["готовься к смерти", "твой конец близок", "ты заплатишь за это"]

    reply_text = random.choice(phrases)
    msg_data = {
        'sender': 'MAX',
        'type': 'text',
        'text': reply_text,
        'timestamp': datetime.now().isoformat()
    }
    if current_username not in messages_history:
        messages_history[current_username] = {}
    if current_chat['name'] not in messages_history[current_username]:
        messages_history[current_username][current_chat['name']] = []
    messages_history[current_username][current_chat['name']].append(msg_data)
    save_chats()
    display_message(msg_data, is_new=True)

    root.after(3000, lambda: [print("3 сек прошло, вызываем run_boss_game"), run_boss_game(winning_action)])

def run_boss_game(winning_action):
    global is_game_running, root
    if is_game_running:
        return
    is_game_running = True
    print("run_boss_game: скрываем главное окно")
    root.withdraw()
    
    try:
        exit_code = final_boss.run_boss_game(winning_action)
        
        print(f"Игра завершена с кодом: {exit_code}")
        
        if exit_code == 0:
            if winning_action == 'restart':
                root.after(1000, restart_sequence)
            else:
                show_custom_ending("Нейтральная концовка",
                                   "Вы не поддались MAX и выдержали,\nно не очистили его от вирусов")
                root.destroy()
        else:
            try:
                pygame.mixer.quit()
                pygame.mixer.init()
                sound_path = get_resource_path(os.path.join('source', 'sound', 'h2.mp3'))
                print(f"Попытка воспроизвести: {sound_path}")
                print(f"Файл существует: {os.path.exists(sound_path)}")
                if os.path.exists(sound_path):
                    sound = pygame.mixer.Sound(sound_path)
                    sound.play()
            except Exception as e:
                print(f"Ошибка воспроизведения h2.mp3: {e}")
                import traceback
                traceback.print_exc()
            show_custom_ending("Плохая концовка",
                               "Вы поддались MAX и теперь\nваша душа у MAX")
            root.destroy()
    except Exception as e:
        print(f"Ошибка при запуске игры: {e}")
        import traceback
        traceback.print_exc()
        is_game_running = False
        root.deiconify()
    finally:
        is_game_running = False

def show_custom_ending(title, message):
    ending_root = tk.Tk()
    ending_root.title(title)
    ending_root.geometry("500x300")
    ending_root.configure(bg='black')
    ending_root.resizable(False, False)
    ending_root.update_idletasks()
    x = (ending_root.winfo_screenwidth() - 500) // 2
    y = (ending_root.winfo_screenheight() - 300) // 2
    ending_root.geometry(f"+{x}+{y}")
    ending_root.attributes('-topmost', True)

    label = tk.Label(ending_root, text=message, fg='white', bg='black',
                     font=('Arial', 16, 'bold'), justify='center')
    label.pack(expand=True, fill='both', padx=20, pady=20)

    def close_ending():
        ending_root.destroy()
        on_closing()

    close_btn = tk.Button(ending_root, text="Закрыть", command=close_ending,
                          bg='#5b2be2', fg='white', font=('Arial', 12), bd=0, padx=10, pady=5)
    close_btn.pack(pady=10)

    ending_root.mainloop()

def send_message(event=None):
    global is_game_running
    if not current_chat:
        return
    text = message_entry.get().strip()
    if not text:
        return
    message_entry.delete(0, END)
    play_click_sound()

    if scary_mode_active and current_chat['name'] == 'MAX':
        user_msg = {
            'sender': current_username,
            'type': 'text',
            'text': text,
            'timestamp': datetime.now().isoformat()
        }
        if current_username not in messages_history:
            messages_history[current_username] = {}
        if current_chat['name'] not in messages_history[current_username]:
            messages_history[current_username][current_chat['name']] = []
        messages_history[current_username][current_chat['name']].append(user_msg)
        save_chats()
        display_message(user_msg, is_new=False)

        if text.lower() == 'restart':
            winning_action = 'restart'
        else:
            winning_action = 'neutral'

        start_boss_battle_with_message(winning_action, text)
        return

    msg_data = {
        'sender': current_username,
        'type': 'text',
        'text': text,
        'timestamp': datetime.now().isoformat()
    }
    
    if current_username not in messages_history:
        messages_history[current_username] = {}
    if current_chat['name'] not in messages_history[current_username]:
        messages_history[current_username][current_chat['name']] = []
    
    messages_history[current_username][current_chat['name']].append(msg_data)
    save_chats()
    display_message(msg_data, is_new=False)

    if current_chat['type'] in ['user', 'student', 'teacher'] and 'phrases' in current_chat:
        root.after(1000, lambda: auto_reply(current_chat))

# ---------- ОТКРЫТЬ ЧАТ ----------
def open_chat(contact):
    global current_chat
    play_click_sound()
    current_chat = contact

    for widget in header.winfo_children():
        widget.destroy()

    header_bg = "#000000" if not scary_mode_active else "#2a0000"
    text_color = "white" if not scary_mode_active else "#ffcccc"
    
    try:
        img = Image.open(contact['avatar_path'])
        img = img.resize((40, 40))
        avatar_img = ImageTk.PhotoImage(img)
        avatar_label = Label(header, image=avatar_img, bg=header_bg)
        avatar_label.image = avatar_img
        avatar_label.pack(side="left", padx=(10, 5))
    except:
        Label(header, text="?", fg=text_color, bg=header_bg, font=("Arial", 14)).pack(side="left", padx=10)

    name_label = Label(header, text=contact['name'], fg=text_color, bg=header_bg, font=("Arial", 14, "bold"))
    name_label.pack(side="left", padx=5)

    if contact['type'] != 'group':
        phone_btn = Button(header, text="📞", fg=text_color, bg=header_bg, bd=0, font=("Arial", 14),
                           command=lambda: call_contact(contact))
        phone_btn.pack(side="right", padx=5)

    if contact['type'] == 'group':
        members_btn = Button(header, text="👥", fg=text_color, bg=header_bg, bd=0, font=("Arial", 14),
                             command=lambda: [play_click_sound(), show_members(contact)])
        members_btn.pack(side="right", padx=10)

    for widget in messages_frame.winfo_children():
        widget.destroy()

    if not scary_mode_active:
        if current_username in messages_history and contact['name'] in messages_history[current_username]:
            for msg in messages_history[current_username][contact['name']]:
                display_message(msg, is_new=False)

# ---------- ОТОБРАЗИТЬ СООБЩЕНИЕ ----------
def display_message(msg, is_new=False):
    sender = msg['sender']
    msg_type = msg.get('type', 'text')
    
    if is_new and sender != current_username:
        play_notification_sound()
    
    msg_container = Frame(messages_frame, bg="#2b2b2b" if not scary_mode_active else "#5a0000")
    msg_container.pack(fill="x", pady=2, padx=10)

    frame_width = messages_frame.winfo_width()
    if frame_width > 100:
        wrap = min(max(frame_width - 80, 200), 700)
    else:
        wrap = 400

    my_msg_bg = "#5b2be2" if not scary_mode_active else "#8b0000"
    other_msg_bg = "#00bfff" if not scary_mode_active else "#b30000"
    text_color = "white"

    if sender == current_username:
        msg_frame = Frame(msg_container, bg=my_msg_bg, padx=10, pady=5)
        msg_frame.pack(side="right")
        
        if msg_type == 'text':
            Label(msg_frame, text=msg['text'], fg=text_color, bg=my_msg_bg,
                  wraplength=wrap, justify=LEFT, font=("Arial", 10)).pack()
        elif msg_type == 'photo':
            try:
                img = Image.open(msg['file_path'])
                img.thumbnail((200, 200))
                photo = ImageTk.PhotoImage(img)
                lbl = Label(msg_frame, image=photo, bg=my_msg_bg, cursor="hand2")
                lbl.image = photo
                lbl.pack()
                lbl.bind("<Button-1>", lambda e: [play_click_sound(), open_file(msg['file_path'])])
            except:
                Label(msg_frame, text="[Фото не загрузилось]", fg=text_color, bg=my_msg_bg).pack()
        elif msg_type == 'video':
            thumb = get_video_thumbnail(msg['file_path'])
            if thumb:
                lbl = Label(msg_frame, image=thumb, bg=my_msg_bg, cursor="hand2")
                lbl.image = thumb
                lbl.pack()
                lbl.bind("<Button-1>", lambda e: [play_click_sound(), open_file(msg['file_path'])])
            else:
                Label(msg_frame, text="[Видео]", fg=text_color, bg=my_msg_bg, cursor="hand2",
                      font=("Arial", 10, "underline")).pack()
                msg_frame.bind("<Button-1>", lambda e: [play_click_sound(), open_file(msg['file_path'])])
    else:
        sender_label = Label(msg_container, text=sender, fg="#cccccc" if not scary_mode_active else "#ffaaaa", bg=msg_container['bg'], font=("Arial", 8))
        sender_label.pack(anchor="w")
        msg_frame = Frame(msg_container, bg=other_msg_bg, padx=10, pady=5)
        msg_frame.pack(anchor="w")
        
        if msg_type == 'text':
            Label(msg_frame, text=msg['text'], fg=text_color, bg=other_msg_bg,
                  wraplength=wrap, justify=LEFT, font=("Arial", 10)).pack()
        elif msg_type == 'photo':
            try:
                img = Image.open(msg['file_path'])
                img.thumbnail((200, 200))
                photo = ImageTk.PhotoImage(img)
                lbl = Label(msg_frame, image=photo, bg=other_msg_bg, cursor="hand2")
                lbl.image = photo
                lbl.pack()
                lbl.bind("<Button-1>", lambda e: [play_click_sound(), open_file(msg['file_path'])])
            except:
                Label(msg_frame, text="[Фото не загрузилось]", fg=text_color, bg=other_msg_bg).pack()
        elif msg_type == 'video':
            thumb = get_video_thumbnail(msg['file_path'])
            if thumb:
                lbl = Label(msg_frame, image=thumb, bg=other_msg_bg, cursor="hand2")
                lbl.image = thumb
                lbl.pack()
                lbl.bind("<Button-1>", lambda e: [play_click_sound(), open_file(msg['file_path'])])
            else:
                Label(msg_frame, text="[Видео]", fg=text_color, bg=other_msg_bg, cursor="hand2",
                      font=("Arial", 10, "underline")).pack()
                msg_frame.bind("<Button-1>", lambda e: [play_click_sound(), open_file(msg['file_path'])])

    messages_frame.update_idletasks()
    messages_canvas.yview_moveto(1.0)

# ---------- АВТООТВЕТ ----------
def auto_reply(contact):
    if current_chat != contact:
        return
    
    base_dir = get_resource_path('')
    
    if scary_mode_active:
        if contact['name'] == 'ч':
            reply_data = {'sender': contact['name'], 'type': 'text', 'text': 'Я ВИЖУ ТЕБЯ!', 'timestamp': datetime.now().isoformat()}
            messages_history[current_username][contact['name']].append(reply_data)
            display_message(reply_data, is_new=True)
            save_chats()
            root.after(1000, lambda: ch_effect())
            return
        elif contact['name'] == 'друн':
            reply_data = {'sender': contact['name'], 'type': 'text', 'text': 'мы больше не друзья', 'timestamp': datetime.now().isoformat()}
            messages_history[current_username][contact['name']].append(reply_data)
            display_message(reply_data, is_new=True)
            save_chats()
            root.after(3000, lambda: drun_effect())
            return
        elif contact['name'] == 'макс' or contact['name'] == 'MAX':
            return
        elif contact['name'] == 'спаси нас' or contact['type'] in ['student', 'teacher']:
            reply_data = {'sender': contact['name'], 'type': 'text', 'text': 'тебе не следовало этого делать', 'timestamp': datetime.now().isoformat()}
            messages_history[current_username][contact['name']].append(reply_data)
            display_message(reply_data, is_new=True)
            save_chats()
            root.after(2000, lambda: fire_effect())
            return
    
    media_allowed = True
    if contact['name'] in ['кот', 'Артур', 'MAX', 'Училка']:
        media_allowed = False
    
    if contact['name'] == 'Навальный':
        video_path = get_resource_path(os.path.join('source', 'video', 'navalniy', 'navalniy.mp4'))
        if os.path.exists(video_path):
            reply_data = {'sender': contact['name'], 'type': 'video', 'file_path': video_path, 'timestamp': datetime.now().isoformat()}
        else:
            reply_data = {'sender': contact['name'], 'type': 'text', 'text': random.choice(contact['phrases']), 'timestamp': datetime.now().isoformat()}
        messages_history[current_username][contact['name']].append(reply_data)
        display_message(reply_data, is_new=True)
        save_chats()
        return
    
    if media_allowed and random.random() < 0.3:
        if random.choice(['photo', 'video']) == 'photo':
            photo_path = get_random_photo()
            if photo_path:
                reply_data = {'sender': contact['name'], 'type': 'photo', 'file_path': photo_path, 'timestamp': datetime.now().isoformat()}
            else:
                reply_data = {'sender': contact['name'], 'type': 'text', 'text': random.choice(contact['phrases']), 'timestamp': datetime.now().isoformat()}
        else:
            video_path = get_random_video()
            if video_path:
                reply_data = {'sender': contact['name'], 'type': 'video', 'file_path': video_path, 'timestamp': datetime.now().isoformat()}
            else:
                reply_data = {'sender': contact['name'], 'type': 'text', 'text': random.choice(contact['phrases']), 'timestamp': datetime.now().isoformat()}
    else:
        if contact['name'] == 'MAX' and random.random() < 0.5:
            scary_phrases = ['позади тебя...', 'я уже рядом...', 'ты чувствуешь этот холод?', 'не оборачивайся...', 'скоро стемнеет...', 'ты не один...']
            reply_data = {'sender': contact['name'], 'type': 'text', 'text': random.choice(scary_phrases), 'timestamp': datetime.now().isoformat()}
            root.after(2000, show_screamer)
        elif contact['type'] == 'teacher':
            teacher_replies = ["Не отвлекайся на уроке!", "Покажи дневник!", "Двойка тебе за такое сообщение!", "Придётся родителей вызвать...", "Лучше бы уроки учил!", "Садись, два!", "Выйди из класса!", "Будешь писать сочинение!"]
            reply_data = {'sender': contact['name'], 'type': 'text', 'text': random.choice(teacher_replies), 'timestamp': datetime.now().isoformat()}
        elif contact['type'] == 'student':
            student_replies = ["Прикольно!", "Ага, понял", "Ну ты даёшь)", "Классно!", "Согласен", "Да ну?", "Интересно...", "Окей", "Круто!", "Не понял...", "Повтори ещё раз", "Мне нравится!"]
            reply_data = {'sender': contact['name'], 'type': 'text', 'text': random.choice(student_replies), 'timestamp': datetime.now().isoformat()}
        else:
            reply_data = {'sender': contact['name'], 'type': 'text', 'text': random.choice(contact['phrases']), 'timestamp': datetime.now().isoformat()}
    
    messages_history[current_username][contact['name']].append(reply_data)
    display_message(reply_data, is_new=True)
    save_chats()

# ---------- ЭФФЕКТЫ СТРАШНОГО РЕЖИМА ----------
def fire_effect():
    root.withdraw()
    gif_path = get_resource_path(os.path.join('source', 'gif', 'fire.gif'))
    sound_path = get_resource_path(os.path.join('source', 'sound', 'h_m5.mp3'))
    try:
        os.startfile(gif_path)
    except:
        pass
    try:
        pygame.mixer.music.load(sound_path)
        pygame.mixer.music.play()
    except:
        pass
    root.after(10000, lambda: show_screamer(final_close=True))

def ch_effect():
    root.withdraw()
    cap = cv2.VideoCapture(0)
    if cap.isOpened():
        webcam_window = Toplevel(root)
        webcam_window.title("WEBCAM")
        webcam_window.geometry("640x480")
        label = Label(webcam_window)
        label.pack()
        def update_frame():
            ret, frame = cap.read()
            if ret:
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                img = Image.fromarray(frame)
                imgtk = ImageTk.PhotoImage(image=img)
                label.imgtk = imgtk
                label.configure(image=imgtk)
            webcam_window.after(10, update_frame)
        update_frame()
        webcam_window.after(5000, webcam_window.destroy)
    def spam_error_windows():
        for i in range(30):
            x = random.randint(0, root.winfo_screenwidth() - 200)
            y = random.randint(0, root.winfo_screenheight() - 100)
            err_win = Toplevel(root)
            err_win.geometry(f"200x100+{x}+{y}")
            err_win.configure(bg='red')
            Label(err_win, text="ТЕБЕ НЕ СПРЯТАТЬСЯ!", fg='white', bg='red', font=("Arial", 14, 'bold')).pack(expand=True)
            err_win.after(300, err_win.destroy)
            root.update()
            time.sleep(0.05)
    threading.Thread(target=spam_error_windows, daemon=True).start()
    root.after(3000, lambda: show_screamer_with_sound(random_scream_photo(), 'h_s2.mp3'))
    root.after(5000, lambda: play_gif(get_resource_path(os.path.join('source', 'gif', 'iseeyou.gif')), None, 5000, lambda: root.destroy()))

def drun_effect():
    root.withdraw()
    root.after(1000, lambda: show_screamer(final_close=False))
    root.after(4000, lambda: start_run_effect())

def start_run_effect():
    gif_path = get_resource_path(os.path.join('source', 'gif', 'run.gif'))
    sound_path = get_resource_path(os.path.join('source', 'sound', 'h_m2.mp3'))
    try:
        os.startfile(gif_path)
    except:
        pass
    try:
        pygame.mixer.music.load(sound_path)
        pygame.mixer.music.play()
    except:
        pass
    def check_music():
        if pygame.mixer.music.get_busy():
            root.after(1000, check_music)
        else:
            on_closing()
    root.after(1000, check_music)

def show_final_max():
    photo_path = get_resource_path(os.path.join('source', 'image', 'max', 'scam.png'))
    sound_path = get_resource_path(os.path.join('source', 'sound', 'h_m1.mp3'))
    final_win = Toplevel(root)
    final_win.title("плохая концовка")
    final_win.geometry("800x600")
    final_win.configure(bg='black')
    try:
        img = Image.open(photo_path)
        img.thumbnail((800, 600), Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(img)
        label = Label(final_win, image=photo, bg='black')
        label.image = photo
        label.pack(expand=True)
    except:
        Label(final_win, text="scam.png", fg='white', bg='black', font=("Arial", 50)).pack(expand=True)
    try:
        pygame.mixer.music.load(sound_path)
        pygame.mixer.music.play(-1)
    except:
        pass
    def on_closing_final():
        pygame.mixer.music.stop()
        on_closing()
    final_win.protocol("WM_DELETE_WINDOW", on_closing_final)

def random_scream_photo():
    scream_dir = get_resource_path(os.path.join('source', 'image', 'scream'))
    photos = [f for f in os.listdir(scream_dir) if f.endswith('.jpg')]
    if photos:
        return os.path.join(scream_dir, random.choice(photos))
    return None

def show_screamer_with_sound(image_path, sound_file):
    global scream_shown
    if scream_shown:
        return
    scream_shown = True
    sound_path = get_resource_path(os.path.join('source', 'sound', sound_file))
    win = Toplevel(root)
    win.attributes('-fullscreen', True)
    win.attributes('-topmost', True)
    win.configure(bg='black')
    try:
        img = Image.open(image_path)
        screen_width = win.winfo_screenwidth()
        screen_height = win.winfo_screenheight()
        img = img.resize((screen_width, screen_height), Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(img)
        label = Label(win, image=photo, bg='black')
        label.image = photo
        label.pack(fill='both', expand=True)
    except:
        Label(win, text="BOO!", fg="red", bg="black", font=("Arial", 200)).pack(expand=True)
    try:
        pygame.mixer.music.load(sound_path)
        pygame.mixer.music.play()
    except:
        pass
    def close_and_reset():
        win.destroy()
        global scream_shown
        scream_shown = False
    win.after(3000, close_and_reset)

def play_gif(gif_path, sound_path, duration_ms, callback=None):
    try:
        os.startfile(gif_path)
    except:
        pass
    if sound_path:
        try:
            pygame.mixer.music.load(sound_path)
            pygame.mixer.music.play()
        except:
            pass
    root.after(duration_ms, lambda: callback() if callback else None)

def show_screamer(final_close=False):
    global scream_shown
    if scream_shown:
        return
    scream_shown = True
    scream_window = Toplevel(root)
    scream_window.attributes('-fullscreen', True)
    scream_window.attributes('-topmost', True)
    scream_window.configure(bg='black')
    scream_num = random.randint(1, 6)
    scream_path = get_resource_path(os.path.join('source', 'image', 'scream', f'{scream_num}.jpg'))
    sound_num = random.randint(1, 7)
    sound_path = get_resource_path(os.path.join('source', 'sound', f'h_s{sound_num}.mp3'))
    try:
        img = Image.open(scream_path)
        screen_width = scream_window.winfo_screenwidth()
        screen_height = scream_window.winfo_screenheight()
        img = img.resize((screen_width, screen_height), Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(img)
        label = Label(scream_window, image=photo, bg='black')
        label.image = photo
        label.pack(fill='both', expand=True)
    except:
        Label(scream_window, text="BOO!", fg="red", bg="black", font=("Arial", 200)).pack(expand=True)
    try:
        pygame.mixer.music.load(sound_path)
        pygame.mixer.music.play()
    except:
        pass
    def close_and_reset():
        scream_window.destroy()
        global scream_shown
        scream_shown = False
        if final_close:
            on_closing()
    scream_window.after(3000, close_and_reset)

# ---------- ГЕНЕРАЦИЯ СООБЩЕНИЙ ГРУППЫ ----------
def generate_group_message():
    global group_message_id
    if not app_running:
        return
    if scary_mode_active:
        if app_running:
            group_message_id = root.after(3000, generate_group_message)
        return
    if current_username not in messages_history:
        if app_running:
            group_message_id = root.after(3000, generate_group_message)
        return
    group = next((c for c in contacts if c['name'] == '4а' or c['name'] == 'спаси нас'), None)
    if not group:
        if app_running:
            group_message_id = root.after(3000, generate_group_message)
        return
    member = random.choice(group['members'])
    if member['name'] == 'Училка':
        school_phrases = ["Тишина в классе!", "Открыли учебники на странице 45", "Кто не сделал домашку?", "Сегодня пишем контрольную", "Не разговариваем на уроке!", "К доске пойдёт...", "Дневники на стол!", "Родители будут в курсе"]
        msg_text = random.choice(school_phrases)
    else:
        school_phrases = ["Когда контрольная?", "Домашнее задание по математике сделали?", "А что задали?", "Учительница сегодня злая", "Перемена!", "Списывать дашь?", "Кто пойдёт к доске?", "Оценки выставили", "Завтра в 8 утра", "Физра отменяется?", "В столовой пирожки дают!", "Я вчера в кино ходил"]
        msg_text = random.choice(school_phrases)
    msg_data = {'sender': member['name'], 'type': 'text', 'text': msg_text, 'timestamp': datetime.now().isoformat()}
    group_name = group['name']
    if group_name not in messages_history[current_username]:
        messages_history[current_username][group_name] = []
    messages_history[current_username][group_name].append(msg_data)
    save_chats()
    if current_chat and current_chat['name'] == group_name:
        display_message(msg_data, is_new=True)
    if app_running:
        group_message_id = root.after(3000, generate_group_message)

# ---------- ПОКАЗАТЬ УЧАСТНИКОВ ГРУППЫ ----------
def show_members(group):
    play_click_sound()
    win = Toplevel(root)
    win.title("MAX | Участники группы")
    win.geometry("300x400")
    win.configure(bg="#111111" if not scary_mode_active else "#3d0000")
    Label(win, text="Участники 4а" if not scary_mode_active else "Участники спаси нас", fg="white", bg=win['bg'], font=("Arial", 16)).pack(pady=10)
    canvas = Canvas(win, bg=win['bg'], highlightthickness=0)
    canvas.pack(side=LEFT, fill=BOTH, expand=True)
    scrollbar = Scrollbar(win, orient=VERTICAL, command=canvas.yview)
    scrollbar.pack(side=RIGHT, fill=Y)
    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.bind('<Configure>', lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    members_frame = Frame(canvas, bg=win['bg'])
    canvas.create_window((0, 0), window=members_frame, anchor="nw")
    for member in group['members']:
        frame = Frame(members_frame, bg="#222222" if not scary_mode_active else "#6b0000")
        frame.pack(fill="x", padx=10, pady=2)
        def on_member_click(m=member):
            play_click_sound()
            contact = add_dynamic_contact(m)
            update_contacts_list(search_var.get())
            win.destroy()
            open_chat(contact)
        frame.bind("<Button-1>", lambda e, m=member: on_member_click(m))
        try:
            img = Image.open(member['avatar_path'])
            img = img.resize((30, 30))
            avatar_img = ImageTk.PhotoImage(img)
            lbl = Label(frame, image=avatar_img, bg=frame['bg'])
            lbl.image = avatar_img
            lbl.pack(side="left", padx=5)
            lbl.bind("<Button-1>", lambda e, m=member: on_member_click(m))
        except:
            Label(frame, text="?", fg="white", bg=frame['bg']).pack(side="left", padx=5)
        Label(frame, text=member['name'], fg="white", bg=frame['bg'], font=("Arial", 12)).pack(side="left", padx=5)

# ---------- ПЕРЕЗАПУСК ----------
def restart_sequence():
    global app_running, group_message_id, root
    
    print("Запуск перезагрузки...")
    
    try:
        pygame.mixer.music.stop()
        pygame.mixer.quit()
    except:
        pass
    
    app_running = False
    
    if group_message_id:
        try:
            root.after_cancel(group_message_id)
        except:
            pass
    
    try:
        root.quit()
        root.destroy()
    except:
        pass
    
    restart_win = tk.Tk()
    restart_win.title("MAX - Переустановка")
    restart_win.geometry("700x300")
    restart_win.configure(bg='black')
    restart_win.resizable(False, False)
    
    def on_restart_close():
        restart_win.destroy()
        on_closing()
    
    restart_win.protocol("WM_DELETE_WINDOW", on_restart_close)
    
    label = tk.Label(restart_win, text="идёт переустановка макс", fg='white', bg='black', font=('Arial', 20))
    label.pack(pady=30)
    
    progress = ttk.Progressbar(restart_win, orient='horizontal', length=400, mode='determinate')
    progress.pack(pady=20)
    
    steps = 100
    interval = 100
    current_step = 0
    
    def update_progress():
        nonlocal current_step
        if current_step < steps:
            current_step += 1
            progress['value'] = current_step
            restart_win.after(interval, update_progress)
        else:
            label.config(text="ХОРОШАЯ КОНЦОВКА!\nвы удалили вирус с макс и теперь он полностью чист")
            try:
                sound_path = get_resource_path(os.path.join('source', 'sound', 'win.mp3'))
                if os.path.exists(sound_path):
                    pygame.mixer.init()
                    pygame.mixer.music.load(sound_path)
                    pygame.mixer.music.play()
            except Exception as e:
                print(f"Ошибка воспроизведения win.mp3: {e}")
            
            btn = tk.Button(restart_win, text="Выход", command=on_restart_close, 
                          bg='gray', fg='white', font=('Arial', 12))
            btn.pack(pady=20)
    
    update_progress()
    restart_win.mainloop()

# ---------- ЭКРАН ВЫБОРА АККАУНТА ----------
def show_account_selection():
    play_click_sound()
    for widget in root.winfo_children():
        widget.destroy()
    root.geometry("500x700")
    canvas = Canvas(root, highlightthickness=0)
    canvas.pack(fill="both", expand=True)
    canvas.bind("<Configure>", lambda e: draw_gradient(canvas))
    frame = Frame(canvas, bg="#000000")
    frame.place(relx=0.5, rely=0.5, anchor="center")
    Label(frame, text="Выберите аккаунт", fg="white", bg="black", font=("Arial", 20)).pack(pady=20)
    users = get_all_users()
    if not users:
        Label(frame, text="Нет зарегистрированных пользователей", fg="white", bg="black").pack(pady=10)
        styled_button(frame, "Создать новый", go_to_registration).pack(pady=10)
    else:
        list_frame = Frame(frame, bg="#222222")
        list_frame.pack(pady=10, padx=20, fill="both", expand=True)
        canvas_list = Canvas(list_frame, bg="#222222", highlightthickness=0, height=300)
        scrollbar = Scrollbar(list_frame, orient="vertical", command=canvas_list.yview)
        scrollable_frame = Frame(canvas_list, bg="#222222")
        scrollable_frame.bind("<Configure>", lambda e: canvas_list.configure(scrollregion=canvas_list.bbox("all")))
        canvas_list.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas_list.configure(yscrollcommand=scrollbar.set)
        for user in users:
            user_btn = Button(scrollable_frame, text=user, font=("Arial", 14), fg="white", bg="#333333", activebackground="#5b2be2", bd=0, padx=20, pady=10, cursor="hand2", command=lambda u=user: [play_click_sound(), login_existing_user(u)])
            user_btn.pack(fill="x", pady=2, padx=10)
        canvas_list.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        styled_button(frame, "Создать новый аккаунт", go_to_registration).pack(pady=10)

def login_existing_user(username):
    load_chats()
    go_to_messenger(username)

# ---------- ЭКРАН РЕГИСТРАЦИИ ----------
def go_to_registration():
    play_click_sound()
    for widget in root.winfo_children():
        widget.destroy()
    root.geometry("500x700")
    canvas = Canvas(root, highlightthickness=0)
    canvas.pack(fill="both", expand=True)
    canvas.bind("<Configure>", lambda e: draw_gradient(canvas))
    frame = Frame(canvas, bg="#000000")
    frame.place(relx=0.5, rely=0.5, anchor="center")
    login_entry = Entry(frame)
    password_entry = Entry(frame, show="*")
    def register():
        play_click_sound()
        login = login_entry.get()
        password = password_entry.get()
        if not login or not password:
            return
        if not check_user(login, password):
            save_user(login, password)
            load_chats()
            init_user_chats(login)
        go_to_messenger(login)
    Label(frame, text="Регистрация", fg="white", bg="black", font=("Arial", 20)).pack(pady=10)
    Label(frame, text="Логин", fg="white", bg="black").pack()
    login_entry.pack()
    Label(frame, text="Пароль", fg="white", bg="black").pack()
    password_entry.pack()
    styled_button(frame, "Зарегистрироваться", register).pack(pady=10)

# ---------- МЕССЕНДЖЕР ----------
def go_to_messenger(username):
    global current_username, header, messages_frame, message_entry, messages_canvas, right_frame, contacts_frame, search_var, dynamic_contacts, app_running

    for widget in root.winfo_children():
        widget.destroy()

    root.geometry("900x700")
    root.grid_rowconfigure(0, weight=1)
    root.grid_columnconfigure(0, weight=1)
    root.grid_columnconfigure(1, weight=3)

    current_username = username
    dynamic_contacts = []
    load_contacts()
    app_running = True

    left = Frame(root, bg="#111111")
    left.grid(row=0, column=0, sticky="nsew")

    top = Frame(left, bg="#111111")
    top.pack(fill="x", padx=10, pady=10)

    try:
        avatar_path = get_resource_path(os.path.join("source", "image", "avatars", "me", "me.jpg"))
        img = Image.open(avatar_path)
        img = img.resize((40, 40))
        avatar_img = ImageTk.PhotoImage(img)
        lbl = Label(top, image=avatar_img, bg="#111111")
        lbl.image = avatar_img
        lbl.pack(side="left", padx=(0, 5))
    except:
        Label(top, text="?", fg="white", bg="#111111", font=("Arial", 14)).pack(side="left")

    name_label = Label(top, text=username, fg="white", bg="#111111", font=("Arial", 12, "bold"))
    name_label.pack(side="left", padx=5)

    search_var = StringVar()
    search_var.trace("w", on_search_change)
    search = Entry(top, textvariable=search_var, bg="#333333", fg="white", insertbackground="white")
    search.pack(side="left", fill="x", expand=True, padx=5)

    global contacts_frame
    contacts_frame = Frame(left, bg="#111111")
    contacts_frame.pack(fill="both", expand=True, padx=10)

    update_contacts_list()

    right_frame = Frame(root, bg="#2b2b2b")
    right_frame.grid(row=0, column=1, sticky="nsew")
    right_frame.grid_rowconfigure(0, weight=0)
    right_frame.grid_rowconfigure(1, weight=1)
    right_frame.grid_rowconfigure(2, weight=0)
    right_frame.grid_columnconfigure(0, weight=1)

    header = Frame(right_frame, bg="#000000", height=50)
    header.grid(row=0, column=0, sticky="ew")
    header.grid_propagate(False)

    messages_container = Frame(right_frame, bg="#2b2b2b")
    messages_container.grid(row=1, column=0, sticky="nsew")
    messages_container.grid_rowconfigure(0, weight=1)
    messages_container.grid_columnconfigure(0, weight=1)

    messages_canvas = Canvas(messages_container, bg="#2b2b2b", highlightthickness=0)
    messages_canvas.grid(row=0, column=0, sticky="nsew")

    scrollbar = Scrollbar(messages_container, orient=VERTICAL, command=messages_canvas.yview)
    scrollbar.grid(row=0, column=1, sticky="ns")
    messages_canvas.configure(yscrollcommand=scrollbar.set)

    messages_frame = Frame(messages_canvas, bg="#2b2b2b")
    messages_canvas.create_window((0, 0), window=messages_frame, anchor="nw", tags="inner_frame")

    def configure_inner_frame(event):
        messages_canvas.configure(scrollregion=messages_canvas.bbox("all"))
        messages_canvas.itemconfig("inner_frame", width=messages_canvas.winfo_width())

    messages_frame.bind("<Configure>", configure_inner_frame)
    messages_canvas.bind("<Configure>", lambda e: messages_canvas.itemconfig("inner_frame", width=e.width))

    input_frame = Frame(right_frame, bg="#333333", height=60)
    input_frame.grid(row=2, column=0, sticky="ew")
    input_frame.grid_propagate(False)
    input_frame.grid_columnconfigure(0, weight=1)

    message_entry = Entry(input_frame, bg="#444444", fg="white", bd=0, font=("Arial", 12), insertbackground="white")
    message_entry.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
    message_entry.bind("<Return>", send_message)

    send_btn = Button(input_frame, text="➤", bg="#5b2be2", fg="white", bd=0, font=("Arial", 14), width=3, command=send_message)
    send_btn.grid(row=0, column=1, padx=(0, 10), pady=10)

    if current_username in messages_history and 'MAX' in messages_history[current_username]:
        pass
    else:
        if current_username not in messages_history:
            messages_history[current_username] = {}
        if 'MAX' not in messages_history[current_username]:
            messages_history[current_username]['MAX'] = []
        hello_msg = {
            'sender': 'MAX',
            'type': 'text',
            'text': 'Рад тебя видеть! Перед началом лучше прочитать read_me.txt',
            'timestamp': datetime.now().isoformat()
        }
        messages_history[current_username]['MAX'].append(hello_msg)
        save_chats()
        readme_path = get_data_path('read_me.txt')
        if os.path.exists(readme_path):
            open_file(readme_path)

    root.after(3000, generate_group_message)

# ---------- ФУНКЦИЯ ЗАКРЫТИЯ ----------
def on_closing():
    """Корректное завершение программы"""
    global app_running, group_message_id
    
    print("Закрытие программы...")
    app_running = False
    
    if group_message_id:
        try:
            root.after_cancel(group_message_id)
        except:
            pass
    
    try:
        pygame.mixer.music.stop()
        pygame.mixer.quit()
    except:
        pass
    
    try:
        if os.path.exists(lock_file):
            os.remove(lock_file)
    except:
        pass
    
    try:
        root.quit()
        root.destroy()
    except:
        pass
    
    sys.exit(0)

# ---------- СТАРТОВЫЙ ЭКРАН ----------
root = tk.Tk()
root.title("MAX")
root.geometry("500x700")
root.protocol("WM_DELETE_WINDOW", on_closing)

def signal_handler(signum, frame):
    print(f"Получен сигнал {signum}")
    on_closing()

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

canvas = Canvas(root, highlightthickness=0)
canvas.pack(fill="both", expand=True)

def create_start_screen():
    canvas.delete("all")
    draw_gradient(canvas)
    width = canvas.winfo_width()
    height = canvas.winfo_height()
    if width <= 1 or height <= 1:
        root.after(100, create_start_screen)
        return
    canvas.create_text(width//2, height//2 - 60,
                       text="Добро пожаловать в MAX!",
                       font=("Arial", 20, "bold"), fill="white", tags="text")
    canvas.create_text(width//2, height//2 - 20,
                       text="вы хотите начать регистрацию?",
                       font=("Arial", 20), fill="white", tags="text")
    button1 = styled_button(canvas, "да", show_account_selection)
    canvas.create_window(width//2 - 80, height//2 + 40, window=button1, tags="button_yes")
    button2 = styled_button(canvas, "нет", lambda: [play_click_sound(), canvas.delete("button_no")])
    canvas.create_window(width//2 + 80, height//2 + 40, window=button2, tags="button_no")

def on_resize(event):
    canvas.delete("text", "button_yes", "button_no")
    width = event.width
    height = event.height
    canvas.create_text(width//2, height//2 - 60,
                       text="Добро пожаловать в MAX!",
                       font=("Arial", 20, "bold"), fill="white", tags="text")
    canvas.create_text(width//2, height//2 - 20,
                       text="вы хотите начать регистрацию?",
                       font=("Arial", 20), fill="white", tags="text")
    button1 = styled_button(canvas, "да", show_account_selection)
    canvas.create_window(width//2 - 80, height//2 + 40, window=button1, tags="button_yes")
    button2 = styled_button(canvas, "нет", lambda: [play_click_sound(), canvas.delete("button_no")])
    canvas.create_window(width//2 + 80, height//2 + 40, window=button2, tags="button_no")

canvas.bind("<Configure>", lambda e: [draw_gradient(e.widget), on_resize(e)])
root.after(100, create_start_screen)

root.mainloop()