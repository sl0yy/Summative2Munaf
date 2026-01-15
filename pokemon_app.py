#!/usr/bin/env python3
"""
Pokemon Explorer
Made by Abdul Munaf
"""

import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
import requests
from io import BytesIO
import threading


class Pokemon:
    # just holds pokemon info from the api

    def __init__(self, data):
        self.id = data.get('id', 0)
        self.name = data.get('name', 'Unknown').capitalize()
        # why does the api give these in weird units lol
        self.height = data.get('height', 0) / 10
        self.weight = data.get('weight', 0) / 10

        self.types = [t['type']['name'].capitalize() for t in data.get('types', [])]
        self.abilities = [a['ability']['name'].replace('-', ' ').title()
                        for a in data.get('abilities', [])]
        self.stats = {s['stat']['name'].replace('-', ' ').title(): s['base_stat']
                     for s in data.get('stats', [])}
        self.sprite_url = data.get('sprites', {}).get('front_default', '')

    def get_type_string(self):
        return ' / '.join(self.types)

    def get_abilities_string(self):
        return ', '.join(self.abilities)

    def get_total_stats(self):
        return sum(self.stats.values())


class PokemonAPI:
    # api stuff

    BASE_URL = "https://pokeapi.co/api/v2"

    # easter egg lol
    MUNAF_DATA = {
        'id': 9999,
        'name': 'munaf',
        'height': 18,  # 1.8m
        'weight': 750,  # 75kg
        'types': [{'type': {'name': 'psychic'}}, {'type': {'name': 'electric'}}],
        'abilities': [
            {'ability': {'name': 'debugging'}},
            {'ability': {'name': 'code-master'}},
            {'ability': {'name': 'coffee-boost'}}
        ],
        'stats': [
            {'stat': {'name': 'hp'}, 'base_stat': 100},
            {'stat': {'name': 'attack'}, 'base_stat': 85},
            {'stat': {'name': 'defense'}, 'base_stat': 90},
            {'stat': {'name': 'special-attack'}, 'base_stat': 150},
            {'stat': {'name': 'special-defense'}, 'base_stat': 95},
            {'stat': {'name': 'speed'}, 'base_stat': 110}
        ],
        'sprites': {'front_default': ''}  # no sprite, its a secret pokemon
    }

    def __init__(self):
        self.cache = {}  # so we dont keep calling api for same pokemon
        self.type_cache = {}

    def get_pokemon(self, identifier):
        identifier = str(identifier).lower().strip()

        # secret pokemon check hehe
        if identifier == 'munaf':
            return Pokemon(self.MUNAF_DATA)

        if identifier in self.cache:
            return self.cache[identifier]

        try:
            response = requests.get(f"{self.BASE_URL}/pokemon/{identifier}", timeout=10)
            response.raise_for_status()
            pokemon = Pokemon(response.json())
            self.cache[pokemon.name.lower()] = pokemon
            self.cache[str(pokemon.id)] = pokemon
            return pokemon
        except:
            return None

    def get_pokemon_list(self, limit=20, offset=0):
        try:
            response = requests.get(f"{self.BASE_URL}/pokemon",
                                   params={'limit': limit, 'offset': offset}, timeout=10)
            response.raise_for_status()
            return [p['name'].capitalize() for p in response.json().get('results', [])]
        except:
            return []

    def get_types(self):
        try:
            response = requests.get(f"{self.BASE_URL}/type", timeout=10)
            response.raise_for_status()
            # filter out weird ones
            types = [t['name'].capitalize() for t in response.json().get('results', [])
                    if t['name'] not in ['unknown', 'shadow']]
            return sorted(types)
        except:
            return []

    def get_pokemon_by_type(self, type_name):
        type_name = type_name.lower()
        if type_name in self.type_cache:
            return self.type_cache[type_name]

        try:
            response = requests.get(f"{self.BASE_URL}/type/{type_name}", timeout=10)
            response.raise_for_status()
            pokemon_list = [p['pokemon']['name'].capitalize()
                          for p in response.json().get('pokemon', [])]
            self.type_cache[type_name] = pokemon_list
            return pokemon_list
        except:
            return []


class PokemonApp:

    # type colors from bulbapedia
    TYPE_COLORS = {
        'Normal': '#A8A878', 'Fire': '#F08030', 'Water': '#6890F0',
        'Electric': '#F8D030', 'Grass': '#78C850', 'Ice': '#98D8D8',
        'Fighting': '#C03028', 'Poison': '#A040A0', 'Ground': '#E0C068',
        'Flying': '#A890F0', 'Psychic': '#F85888', 'Bug': '#A8B820',
        'Rock': '#B8A038', 'Ghost': '#705898', 'Dragon': '#7038F8',
        'Dark': '#705848', 'Steel': '#B8B8D0', 'Fairy': '#EE99AC'
    }

    # ui colors
    BG_COLOR = "#1a1a2e"
    CARD_COLOR = "#16213e"
    ACCENT_COLOR = "#e94560"
    TEXT_COLOR = "#eaeaea"
    SECONDARY_TEXT = "#a0a0a0"

    def __init__(self, root):
        self.root = root
        self.root.title("Pokemon Explorer - By Abdul Munaf")
        self.root.geometry("1000x700")
        self.root.minsize(900, 600)
        self.root.configure(bg=self.BG_COLOR)

        self.api = PokemonAPI()
        self.current_pokemon = None
        self.favorites = []
        self.pokemon_images = {}

        self.setup_styles()
        self.create_widgets()
        self.load_initial_data()

    def setup_styles(self):
        self.style = ttk.Style()
        self.style.theme_use('clam')

        # bunch of style configs
        self.style.configure('TFrame', background=self.BG_COLOR)
        self.style.configure('Card.TFrame', background=self.CARD_COLOR)
        self.style.configure('TLabel', background=self.BG_COLOR, foreground=self.TEXT_COLOR)
        self.style.configure('Card.TLabel', background=self.CARD_COLOR, foreground=self.TEXT_COLOR)
        self.style.configure('Title.TLabel', background=self.BG_COLOR, foreground=self.TEXT_COLOR,
                           font=('Segoe UI', 22, 'bold'))
        self.style.configure('Pokemon.TLabel', background=self.CARD_COLOR, foreground=self.TEXT_COLOR,
                           font=('Segoe UI', 20, 'bold'))
        self.style.configure('Heading.TLabel', background=self.CARD_COLOR, foreground=self.TEXT_COLOR,
                           font=('Segoe UI', 11, 'bold'))
        self.style.configure('Secondary.TLabel', background=self.CARD_COLOR, foreground=self.SECONDARY_TEXT,
                           font=('Segoe UI', 9))
        self.style.configure('Footer.TLabel', background=self.BG_COLOR, foreground=self.SECONDARY_TEXT,
                           font=('Segoe UI', 9))
        self.style.configure('Accent.TButton', font=('Segoe UI', 10, 'bold'))
        self.style.map('Accent.TButton',
                      background=[('active', self.ACCENT_COLOR), ('!active', '#c73e54')])
        self.style.configure('TEntry', fieldbackground=self.CARD_COLOR, foreground=self.TEXT_COLOR)
        self.style.configure('TCombobox', fieldbackground=self.CARD_COLOR, foreground='black')
        self.style.configure('TLabelframe', background=self.BG_COLOR)
        self.style.configure('TLabelframe.Label', background=self.BG_COLOR, foreground=self.ACCENT_COLOR,
                           font=('Segoe UI', 10, 'bold'))

    def create_widgets(self):
        # header
        header = ttk.Frame(self.root)
        header.pack(fill='x', padx=20, pady=(15, 10))

        ttk.Label(header, text="Pokemon Explorer", style='Title.TLabel').pack(side='left')
        ttk.Label(header, text="Search and discover your favorite Pokemon",
                 style='Footer.TLabel').pack(side='left', padx=(15, 0), pady=(8, 0))

        # main frame
        main = ttk.Frame(self.root)
        main.pack(fill='both', expand=True, padx=20, pady=(0, 10))

        # left side
        left_panel = ttk.Frame(main, width=280)
        left_panel.pack(side='left', fill='y', padx=(0, 15))
        left_panel.pack_propagate(False)

        self.create_search_section(left_panel)
        self.create_filter_section(left_panel)
        self.create_list_section(left_panel)

        # right side - details
        self.create_detail_section(main)

        # footer
        self.create_footer()

    def create_search_section(self, parent):
        frame = ttk.LabelFrame(parent, text="Search", padding=15)
        frame.pack(fill='x', pady=(0, 10))

        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(frame, textvariable=self.search_var, font=('Segoe UI', 11))
        search_entry.pack(fill='x', pady=(0, 10))
        search_entry.bind('<Return>', lambda e: self.search_pokemon())

        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill='x')

        search_btn = tk.Button(btn_frame, text="Search", command=self.search_pokemon,
                              bg=self.ACCENT_COLOR, fg='white', font=('Segoe UI', 9, 'bold'),
                              relief='flat', padx=15, pady=5, cursor='hand2')
        search_btn.pack(side='left', padx=(0, 5))

        random_btn = tk.Button(btn_frame, text="Random", command=self.random_pokemon,
                              bg=self.CARD_COLOR, fg=self.TEXT_COLOR, font=('Segoe UI', 9),
                              relief='flat', padx=15, pady=5, cursor='hand2')
        random_btn.pack(side='left')

        ttk.Label(frame, text="Try: Pikachu, Charizard, or ID like 25",
                 style='Secondary.TLabel').pack(anchor='w', pady=(10, 0))

    def create_filter_section(self, parent):
        frame = ttk.LabelFrame(parent, text="Filter by Type", padding=15)
        frame.pack(fill='x', pady=(0, 10))

        self.type_var = tk.StringVar(value="All Types")
        self.type_combo = ttk.Combobox(frame, textvariable=self.type_var,
                                       state="readonly", font=('Segoe UI', 10))
        self.type_combo.pack(fill='x')
        self.type_combo.bind('<<ComboboxSelected>>', self.filter_by_type)

    def create_list_section(self, parent):
        frame = ttk.LabelFrame(parent, text="Pokemon List", padding=10)
        frame.pack(fill='both', expand=True)

        list_frame = ttk.Frame(frame)
        list_frame.pack(fill='both', expand=True)

        self.pokemon_listbox = tk.Listbox(list_frame, font=('Segoe UI', 10),
                                          bg=self.CARD_COLOR, fg=self.TEXT_COLOR,
                                          selectbackground=self.ACCENT_COLOR,
                                          selectforeground='white',
                                          relief='flat', highlightthickness=0)
        self.pokemon_listbox.pack(side='left', fill='both', expand=True)

        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.pokemon_listbox.yview)
        scrollbar.pack(side='right', fill='y')
        self.pokemon_listbox.configure(yscrollcommand=scrollbar.set)

        self.pokemon_listbox.bind('<<ListboxSelect>>', self.on_pokemon_select)
        self.pokemon_listbox.bind('<Double-1>', self.on_pokemon_double_click)

        # page nav
        nav_frame = ttk.Frame(frame)
        nav_frame.pack(fill='x', pady=(10, 0))

        self.offset = 0
        self.limit = 20

        tk.Button(nav_frame, text="<", command=self.prev_page,
                 bg=self.CARD_COLOR, fg=self.TEXT_COLOR, relief='flat',
                 font=('Segoe UI', 9), width=3, cursor='hand2').pack(side='left')

        self.page_label = ttk.Label(nav_frame, text="Page 1")
        self.page_label.pack(side='left', padx=10)

        tk.Button(nav_frame, text=">", command=self.next_page,
                 bg=self.CARD_COLOR, fg=self.TEXT_COLOR, relief='flat',
                 font=('Segoe UI', 9), width=3, cursor='hand2').pack(side='left')

    def create_detail_section(self, parent):
        self.detail_card = tk.Frame(parent, bg=self.CARD_COLOR)
        self.detail_card.pack(side='left', fill='both', expand=True)

        inner = tk.Frame(self.detail_card, bg=self.CARD_COLOR, padx=30, pady=20)
        inner.pack(fill='both', expand=True)

        # top part - image + info
        top_frame = tk.Frame(inner, bg=self.CARD_COLOR)
        top_frame.pack(fill='x', pady=(0, 20))

        self.image_label = tk.Label(top_frame, bg=self.CARD_COLOR)
        self.image_label.pack(side='left', padx=(0, 30))

        info_frame = tk.Frame(top_frame, bg=self.CARD_COLOR)
        info_frame.pack(side='left', fill='both', expand=True)

        self.name_label = tk.Label(info_frame, text="Select a Pokemon",
                                   bg=self.CARD_COLOR, fg=self.TEXT_COLOR,
                                   font=('Segoe UI', 24, 'bold'), anchor='w')
        self.name_label.pack(anchor='w')

        self.id_label = tk.Label(info_frame, text="",
                                bg=self.CARD_COLOR, fg=self.SECONDARY_TEXT,
                                font=('Segoe UI', 12), anchor='w')
        self.id_label.pack(anchor='w')

        self.types_frame = tk.Frame(info_frame, bg=self.CARD_COLOR)
        self.types_frame.pack(anchor='w', pady=(10, 0))

        # height/weight
        physical_frame = tk.Frame(info_frame, bg=self.CARD_COLOR)
        physical_frame.pack(anchor='w', pady=(15, 0))

        tk.Label(physical_frame, text="Height:", bg=self.CARD_COLOR,
                fg=self.SECONDARY_TEXT, font=('Segoe UI', 10)).pack(side='left')
        self.height_label = tk.Label(physical_frame, text="-", bg=self.CARD_COLOR,
                                    fg=self.TEXT_COLOR, font=('Segoe UI', 10, 'bold'))
        self.height_label.pack(side='left', padx=(5, 20))

        tk.Label(physical_frame, text="Weight:", bg=self.CARD_COLOR,
                fg=self.SECONDARY_TEXT, font=('Segoe UI', 10)).pack(side='left')
        self.weight_label = tk.Label(physical_frame, text="-", bg=self.CARD_COLOR,
                                    fg=self.TEXT_COLOR, font=('Segoe UI', 10, 'bold'))
        self.weight_label.pack(side='left', padx=(5, 0))

        # abilities
        abilities_frame = tk.Frame(info_frame, bg=self.CARD_COLOR)
        abilities_frame.pack(anchor='w', pady=(10, 0))

        tk.Label(abilities_frame, text="Abilities:", bg=self.CARD_COLOR,
                fg=self.SECONDARY_TEXT, font=('Segoe UI', 10)).pack(side='left')
        self.abilities_label = tk.Label(abilities_frame, text="-", bg=self.CARD_COLOR,
                                       fg=self.TEXT_COLOR, font=('Segoe UI', 10),
                                       wraplength=300, justify='left')
        self.abilities_label.pack(side='left', padx=(5, 0))

        # stats
        stats_header = tk.Label(inner, text="Base Stats", bg=self.CARD_COLOR,
                               fg=self.TEXT_COLOR, font=('Segoe UI', 14, 'bold'), anchor='w')
        stats_header.pack(anchor='w', pady=(10, 15))

        self.stats_frame = tk.Frame(inner, bg=self.CARD_COLOR)
        self.stats_frame.pack(fill='x')

        self.stat_bars = {}
        stat_names = ['Hp', 'Attack', 'Defense', 'Special Attack', 'Special Defense', 'Speed']

        for stat in stat_names:
            row = tk.Frame(self.stats_frame, bg=self.CARD_COLOR)
            row.pack(fill='x', pady=3)

            tk.Label(row, text=stat, bg=self.CARD_COLOR, fg=self.SECONDARY_TEXT,
                    font=('Segoe UI', 9), width=14, anchor='e').pack(side='left')

            bar_bg = tk.Frame(row, bg='#2a2a4a', height=12, width=200)
            bar_bg.pack(side='left', padx=(10, 10))
            bar_bg.pack_propagate(False)

            bar_fill = tk.Frame(bar_bg, bg=self.ACCENT_COLOR, height=12)
            bar_fill.place(x=0, y=0, relheight=1)

            value_label = tk.Label(row, text="0", bg=self.CARD_COLOR,
                                  fg=self.TEXT_COLOR, font=('Segoe UI', 9, 'bold'), width=4)
            value_label.pack(side='left')

            self.stat_bars[stat] = (bar_bg, bar_fill, value_label)

        self.total_label = tk.Label(inner, text="Total: -", bg=self.CARD_COLOR,
                                   fg=self.ACCENT_COLOR, font=('Segoe UI', 12, 'bold'))
        self.total_label.pack(anchor='w', pady=(15, 0))

        # fav btn
        self.fav_btn = tk.Button(inner, text="+ Add to Favorites", command=self.toggle_favorite,
                                bg=self.ACCENT_COLOR, fg='white', font=('Segoe UI', 10, 'bold'),
                                relief='flat', padx=20, pady=8, cursor='hand2')
        self.fav_btn.pack(anchor='w', pady=(20, 0))

        # favorites section
        fav_section = tk.Frame(inner, bg=self.CARD_COLOR)
        fav_section.pack(fill='x', pady=(25, 0))

        tk.Label(fav_section, text="Favorites", bg=self.CARD_COLOR,
                fg=self.TEXT_COLOR, font=('Segoe UI', 12, 'bold')).pack(anchor='w')

        self.fav_container = tk.Frame(fav_section, bg=self.CARD_COLOR)
        self.fav_container.pack(fill='x', pady=(10, 0))

        self.fav_labels = []
        self.no_fav_label = tk.Label(self.fav_container, text="No favorites yet - double click to add!",
                                    bg=self.CARD_COLOR, fg=self.SECONDARY_TEXT,
                                    font=('Segoe UI', 9, 'italic'))
        self.no_fav_label.pack(anchor='w')

        self.compare_btn = tk.Button(fav_section, text="Compare Favorites", command=self.compare_favorites,
                                    bg=self.CARD_COLOR, fg=self.TEXT_COLOR, font=('Segoe UI', 9),
                                    relief='flat', padx=15, pady=5, cursor='hand2', state='disabled')
        self.compare_btn.pack(anchor='w', pady=(10, 0))

    def create_footer(self):
        footer = tk.Frame(self.root, bg=self.BG_COLOR)
        footer.pack(fill='x', padx=20, pady=(0, 15))

        tk.Label(footer, text="Made by Abdul Munaf", bg=self.BG_COLOR,
                fg=self.SECONDARY_TEXT, font=('Segoe UI', 9)).pack(side='left')

        tk.Label(footer, text="Data from PokeAPI.co", bg=self.BG_COLOR,
                fg=self.SECONDARY_TEXT, font=('Segoe UI', 9)).pack(side='right')

    def load_initial_data(self):
        types = self.api.get_types()
        self.type_combo['values'] = ['All Types'] + types
        self.update_pokemon_list()

    def update_pokemon_list(self, pokemon_list=None):
        self.pokemon_listbox.delete(0, tk.END)
        if pokemon_list is None:
            pokemon_list = self.api.get_pokemon_list(self.limit, self.offset)
        for pokemon in pokemon_list:
            self.pokemon_listbox.insert(tk.END, f"  {pokemon}")
        page = (self.offset // self.limit) + 1
        self.page_label.configure(text=f"Page {page}")

    def search_pokemon(self):
        query = self.search_var.get().strip()
        if not query:
            messagebox.showwarning("Oops!", "Please enter a Pokemon name or ID")
            return

        self.name_label.configure(text="Loading...")
        self.root.update()

        # run in thread so ui doesnt freeze
        def fetch():
            pokemon = self.api.get_pokemon(query)
            self.root.after(0, lambda: self.display_pokemon(pokemon))

        threading.Thread(target=fetch, daemon=True).start()

    def random_pokemon(self):
        import random
        pokemon_id = random.randint(1, 898)
        self.search_var.set(str(pokemon_id))
        self.search_pokemon()

    def filter_by_type(self, event=None):
        selected_type = self.type_var.get()
        if selected_type == "All Types":
            self.offset = 0
            self.update_pokemon_list()
        else:
            pokemon_list = self.api.get_pokemon_by_type(selected_type)
            self.update_pokemon_list(pokemon_list[:50])

    def on_pokemon_select(self, event):
        selection = self.pokemon_listbox.curselection()
        if selection:
            pokemon_name = self.pokemon_listbox.get(selection[0]).strip()
            self.search_var.set(pokemon_name)
            self.search_pokemon()

    def on_pokemon_double_click(self, event):
        self.on_pokemon_select(event)
        self.root.after(500, self.toggle_favorite)

    def display_pokemon(self, pokemon):
        if pokemon is None:
            messagebox.showerror("Not Found", "Couldn't find that Pokemon!")
            self.name_label.configure(text="Not Found")
            return

        self.current_pokemon = pokemon
        self.name_label.configure(text=pokemon.name)
        self.id_label.configure(text=f"#{pokemon.id:03d}")

        # clear old type labels
        for widget in self.types_frame.winfo_children():
            widget.destroy()

        for ptype in pokemon.types:
            color = self.TYPE_COLORS.get(ptype, '#888888')
            type_label = tk.Label(self.types_frame, text=ptype, bg=color, fg='white',
                                 font=('Segoe UI', 9, 'bold'), padx=12, pady=3)
            type_label.pack(side='left', padx=(0, 5))

        self.height_label.configure(text=f"{pokemon.height}m")
        self.weight_label.configure(text=f"{pokemon.weight}kg")
        self.abilities_label.configure(text=pokemon.get_abilities_string())

        # update stat bars
        max_stat = 255
        for stat_name, (bar_bg, bar_fill, value_label) in self.stat_bars.items():
            stat_value = pokemon.stats.get(stat_name, 0)
            value_label.configure(text=str(stat_value))
            bar_width = int((stat_value / max_stat) * 200)

            # different colors for diff ranges
            if stat_value < 50:
                color = "#e74c3c"
            elif stat_value < 80:
                color = "#f39c12"
            elif stat_value < 100:
                color = "#2ecc71"
            else:
                color = "#00d4aa"

            bar_fill.configure(bg=color)
            bar_fill.place(x=0, y=0, width=bar_width, relheight=1)

        self.total_label.configure(text=f"Total: {pokemon.get_total_stats()}")

        if pokemon.name in self.favorites:
            self.fav_btn.configure(text="- Remove from Favorites")
        else:
            self.fav_btn.configure(text="+ Add to Favorites")

        self.load_pokemon_image(pokemon)

    def load_pokemon_image(self, pokemon):
        if not pokemon.sprite_url:
            return

        def fetch_image():
            try:
                response = requests.get(pokemon.sprite_url, timeout=10)
                response.raise_for_status()
                image_data = Image.open(BytesIO(response.content))
                image_data = image_data.resize((120, 120), Image.LANCZOS)
                photo = ImageTk.PhotoImage(image_data)
                self.pokemon_images[pokemon.name] = photo
                self.root.after(0, lambda: self.image_label.configure(image=photo))
            except:
                pass  # whatever if image fails

        if pokemon.name in self.pokemon_images:
            self.image_label.configure(image=self.pokemon_images[pokemon.name])
        else:
            threading.Thread(target=fetch_image, daemon=True).start()

    def toggle_favorite(self):
        if not self.current_pokemon:
            return

        name = self.current_pokemon.name
        if name in self.favorites:
            self.favorites.remove(name)
            self.fav_btn.configure(text="+ Add to Favorites")
        else:
            if len(self.favorites) >= 6:
                messagebox.showwarning("Limit", "Max 6 favorites! Remove one first.")
                return
            self.favorites.append(name)
            self.fav_btn.configure(text="- Remove from Favorites")

        self.update_favorites_display()

    def update_favorites_display(self):
        for label in self.fav_labels:
            label.destroy()
        self.fav_labels.clear()

        if not self.favorites:
            self.no_fav_label.pack(anchor='w')
            self.compare_btn.configure(state='disabled')
        else:
            self.no_fav_label.pack_forget()
            for name in self.favorites:
                label = tk.Label(self.fav_container, text=name, bg='#2a2a4a',
                               fg=self.TEXT_COLOR, font=('Segoe UI', 9),
                               padx=10, pady=5, cursor='hand2')
                label.pack(side='left', padx=(0, 5))
                label.bind('<Button-1>', lambda e, n=name: self.load_favorite(n))
                self.fav_labels.append(label)

            if len(self.favorites) >= 2:
                self.compare_btn.configure(state='normal')
            else:
                self.compare_btn.configure(state='disabled')

    def load_favorite(self, name):
        self.search_var.set(name)
        self.search_pokemon()

    def compare_favorites(self):
        if len(self.favorites) < 2:
            return

        win = tk.Toplevel(self.root)
        win.title("Compare Pokemon")
        win.geometry("700x450")
        win.configure(bg=self.BG_COLOR)

        tk.Label(win, text="Pokemon Comparison", bg=self.BG_COLOR, fg=self.TEXT_COLOR,
                font=('Segoe UI', 18, 'bold')).pack(pady=20)

        container = tk.Frame(win, bg=self.BG_COLOR)
        container.pack(fill='both', expand=True, padx=20)

        stat_names = ['Hp', 'Attack', 'Defense', 'Special Attack', 'Special Defense', 'Speed']

        for col, name in enumerate(self.favorites):
            pokemon = self.api.get_pokemon(name)
            if not pokemon:
                continue

            card = tk.Frame(container, bg=self.CARD_COLOR, padx=15, pady=15)
            card.grid(row=0, column=col, padx=5, pady=5, sticky='n')

            tk.Label(card, text=pokemon.name, bg=self.CARD_COLOR, fg=self.TEXT_COLOR,
                    font=('Segoe UI', 14, 'bold')).pack()
            tk.Label(card, text=pokemon.get_type_string(), bg=self.CARD_COLOR,
                    fg=self.SECONDARY_TEXT, font=('Segoe UI', 9)).pack(pady=(5, 10))

            for stat in stat_names:
                value = pokemon.stats.get(stat, 0)
                tk.Label(card, text=f"{stat}: {value}", bg=self.CARD_COLOR,
                        fg=self.TEXT_COLOR, font=('Segoe UI', 10)).pack(anchor='w')

            tk.Label(card, text=f"Total: {pokemon.get_total_stats()}", bg=self.CARD_COLOR,
                    fg=self.ACCENT_COLOR, font=('Segoe UI', 11, 'bold')).pack(pady=(10, 0))

        tk.Label(win, text="Made by Abdul Munaf", bg=self.BG_COLOR,
                fg=self.SECONDARY_TEXT, font=('Segoe UI', 8)).pack(side='bottom', pady=10)

    def prev_page(self):
        if self.offset >= self.limit:
            self.offset -= self.limit
            self.update_pokemon_list()

    def next_page(self):
        self.offset += self.limit
        self.update_pokemon_list()


def main():
    root = tk.Tk()
    app = PokemonApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
