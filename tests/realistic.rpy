# Синтетический тест в стиле Ren'Py (НЕ из игры): проверка define/default/call/return/and/or/not
init python:
    def day_time():
        return 1
    x = 5

define sl = Character(u"Славя", color="#ffb400")
define me = Character('Семён', color="#fff")
define voice_unit = Character(None)
default love = 0
default met_unit = False
default day = 1
default pname = "Семён"
image bg x = "bg/x.jpg"

label start:
    scene bg int_house_of_sl_day with dissolve
    show sl smile pioneer at center with dissolve
    play music music_list["door"] fadeout 3
    window show
    sl "Привет, [name]! Тебя зовут [pname]."
    call greet
    me "Вернулись."
    menu:
        "Помочь":
            $ love = love + 2
            $ met_unit = True
        "Уйти" if love > 5:
            $ love -= 1
    call decide
    $ pname = "Алиса"
    sl "Теперь ты [pname]."
    menu:
        "Скрытый вариант" if love > 5:
            "никогда"
        "Видимый, если помог" if met_unit:
            sl "Спасибо ещё раз!"
        "Всегда, [pname]":
            sl "Ладно."
    jump finale

label greet:
    sl "Добро пожаловать!"
    if love == 0 and not met_unit:
        me "Мы ещё не знакомы."
    return

label decide:
    if love >= 2 and met_unit:
        sl "Ты мне помог!"
    elif love > 0 or day == 2:
        sl "Ну... ладно."
    else:
        sl "Эх."
    if not (love < 1 or day > 3):
        me "Всё хорошо."
    return

label finale:
    scene cg d1_test with fade
    hide sl with dissolve
    "Конец."
    return

label never_used:
    "Сюда никто не прыгает."
    jump finale
