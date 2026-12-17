init:
    $ prologue = 0
label prologue:
    $ set_mode_adv()
    $ reload_names()
    play music music_list["a_promise_from_distant_days_v2"] fadein 3
    $ renpy.pause(3)
    scene anim prolog_1
    with fade3
    window show
    "Мне опять снился сон."
    "{i}Этот{/i} сон..."
    window hide
    scene black
    with fade3
    scene bg ext_camp_entrance_night
    show owl:
        pos (931, 88)
    show prologue_dream
    with fade3
    window show
    dreamgirl "Ты пойдёшь со мной?"
    "Пойду?.."
    window hide
    $ renpy.pause(2)
    menu:
        "Да, я пойду с тобой" if True:
            $ prologue = 1
        "Нет, я останусь здесь" if True:
            pass
    $ renpy.pause(1)
    window show
    "Каждый раз так сложно решить, что же ответить."
    stop music fadeout 5
    "Наверное, в этом есть доля правды, ведь компьютер на 90%% обеспечивает моё общение с внешним миром."
    play sound_loop sfx_keyboard_mouse_computer_noise fadein 3
    play sound "sound/sfx/door_open.ogg"
    stop sound_loop fadeout 2
    scene anim 1_prologue
    with fade3
    $ renpy.pause(9.4, hard=True)
    $ set_mode_nvl()
    "Конечно, всё начиналось не так..."
    nvl clear
    show blinking with dissolve
    hide blinking
    jump opening
label opening:
    $ renpy.movie_cutscene("video/opening.ogv")
    jump day1
label day1:
    "Конец фрагмента."
