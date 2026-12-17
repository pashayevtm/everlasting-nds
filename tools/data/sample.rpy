label start:
    scene bg ext_camp_gates_day with fade
    play music music_list["door"]
    show sl normal pioneer at center
    "Ты открываешь глаза.{w} Автобус стоит на остановке."
    me "Где это я?"
    sl "Привет! Добро пожаловать в «Совёнок»!"
    $ love = 0
    menu:
        "Поздороваться":
            $ love += 2
            me "Привет!"
        "Промолчать":
            me "..."
    if love >= 2:
        sl "Какой вежливый!"
    elif love == 1:
        sl "Хм."
    else:
        sl "Ты всегда такой молчаливый?"
    jump day1
label day1:
    hide sl
    "Конец тестового отрывка."
