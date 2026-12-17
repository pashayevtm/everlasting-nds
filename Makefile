#---------------------------------------------------------------------------------
# Основано на официальном шаблоне devkitPro/nds-examples (ds_rules, bin2o, NitroFS).
# Сборка:  make data   (сценарий, шрифт, ресурсы -> embed/ и nitrofs/; результат закоммичен)
#          make        (-> everlasting.nds)        make test (проверки на ПК)
#---------------------------------------------------------------------------------
.SUFFIXES:
#---------------------------------------------------------------------------------

# data / test / clean работают и без devkitPro (нужны только Python и gcc)
ifeq ($(strip $(MAKECMDGOALS)),)
NEED_TOOLCHAIN := 1
else
NEED_TOOLCHAIN := $(filter-out data test clean blocksds,$(MAKECMDGOALS))
endif

ifneq ($(strip $(NEED_TOOLCHAIN)),)
ifeq ($(strip $(DEVKITARM)),)
$(error "Please set DEVKITARM in your environment. export DEVKITARM=<path to>devkitARM")
endif
include $(DEVKITARM)/ds_rules
endif

#---------------------------------------------------------------------------------
TARGET   := everlasting
BUILD    := build
SOURCES  := source engine
INCLUDES := engine
DATA     := embed
GRAPHICS :=
AUDIO    :=
ICON     :=
NITRO    := nitrofs

#---------------------------------------------------------------------------------
# options for code generation
#---------------------------------------------------------------------------------
ARCH     := -march=armv5te -mtune=arm946e-s

CFLAGS   := -g -Wall -O2 -ffunction-sections -fdata-sections\
            $(ARCH) $(INCLUDE) -DARM9
CXXFLAGS := $(CFLAGS) -fno-rtti -fno-exceptions
ASFLAGS  := -g $(ARCH)
LDFLAGS   = -specs=ds_arm9.specs -g $(ARCH) -Wl,-Map,$(notdir $*.map)

LIBS     := -lnds9

# NitroFS
ifneq ($(strip $(NITRO)),)
LIBS := -lfilesystem -lfat $(LIBS)
endif

# maxmod
ifneq ($(strip $(AUDIO)),)
LIBS := -lmm9 $(LIBS)
endif

LIBDIRS  := $(LIBNDS) $(PORTLIBS)

#---------------------------------------------------------------------------------
ifneq ($(BUILD),$(notdir $(CURDIR)))
#---------------------------------------------------------------------------------

export OUTPUT := $(CURDIR)/$(TARGET)

export VPATH := $(CURDIR)/$(subst /,,$(dir $(ICON)))\
                $(foreach dir,$(SOURCES),$(CURDIR)/$(dir))\
                $(foreach dir,$(DATA),$(CURDIR)/$(dir))\
                $(foreach dir,$(GRAPHICS),$(CURDIR)/$(dir))

export DEPSDIR := $(CURDIR)/$(BUILD)

CFILES   := $(foreach dir,$(SOURCES),$(notdir $(wildcard $(dir)/*.c)))
CPPFILES := $(foreach dir,$(SOURCES),$(notdir $(wildcard $(dir)/*.cpp)))
SFILES   := $(foreach dir,$(SOURCES),$(notdir $(wildcard $(dir)/*.s)))
PNGFILES := $(foreach dir,$(GRAPHICS),$(notdir $(wildcard $(dir)/*.tga)))
BINFILES := $(foreach dir,$(DATA),$(notdir $(wildcard $(dir)/*.*)))

# prepare NitroFS directory
ifneq ($(strip $(NITRO)),)
export NITRO_FILES := $(CURDIR)/$(NITRO)
endif

# get audio list for maxmod
ifneq ($(strip $(AUDIO)),)
export MODFILES := $(foreach dir,$(notdir $(wildcard $(AUDIO)/*.*)),$(CURDIR)/$(AUDIO)/$(dir))
ifneq ($(strip $(NITRO)),)
export SOUNDBANK := $(NITRO_FILES)/soundbank.bin
else
export SOUNDBANK := soundbank.bin
BINFILES += $(SOUNDBANK)
endif
endif

ifeq ($(strip $(CPPFILES)),)
export LD := $(CC)
else
export LD := $(CXX)
endif

export OFILES_BIN := $(addsuffix .o,$(BINFILES))
export OFILES_SOURCES := $(CPPFILES:.cpp=.o) $(CFILES:.c=.o) $(SFILES:.s=.o)
export OFILES := $(PNGFILES:.tga=.o) $(OFILES_BIN) $(OFILES_SOURCES)
export HFILES := $(PNGFILES:.tga=.h) $(addsuffix .h,$(subst .,_,$(BINFILES)))

export INCLUDE := $(foreach dir,$(INCLUDES),-iquote $(CURDIR)/$(dir))\
                  $(foreach dir,$(LIBDIRS),-I$(dir)/include)\
                  -I$(CURDIR)/$(BUILD)

export LIBPATHS := $(foreach dir,$(LIBDIRS),-L$(dir)/lib)

ifeq ($(strip $(ICON)),)
icons := $(wildcard *.bmp)
ifneq (,$(findstring $(TARGET).bmp,$(icons)))
export GAME_ICON := $(CURDIR)/$(TARGET).bmp
else
ifneq (,$(findstring icon.bmp,$(icons)))
export GAME_ICON := $(CURDIR)/icon.bmp
endif
endif
else
ifeq ($(suffix $(ICON)), .grf)
export GAME_ICON := $(CURDIR)/$(ICON)
else
export GAME_ICON := $(CURDIR)/$(BUILD)/$(notdir $(basename $(ICON))).grf
endif
endif

.PHONY: $(BUILD) clean data test blocksds

#---------------------------------------------------------------------------------
$(BUILD):
	@mkdir -p $@
	@$(MAKE) --no-print-directory -C $(BUILD) -f $(CURDIR)/Makefile

#---------------------------------------------------------------------------------
clean:
	@echo clean ...
	@rm -fr $(BUILD) $(TARGET).elf $(TARGET).nds $(SOUNDBANK)

#---------------------------------------------------------------------------------
# наши цели (ресурсы и тесты на ПК)
#---------------------------------------------------------------------------------
RPY    ?= data/sample.rpy
ASSETS ?= data/assets_sample

data:
	python3 tools/rpy2bin.py embed/script.bin $(RPY)
	cp data/font.bin embed/font.bin
	python3 tools/mkassets.py embed/assets.bin $(ASSETS)
	cp embed/assets.bin nitrofs/assets.bin
	cp embed/script.bin nitrofs/script.bin
	cp embed/font.bin nitrofs/font.bin
	cp data/config.cfg nitrofs/config.bin
	python3 tools/mkaudio.py nitrofs/audio.bin data/audio.tsv

test:
	python3 tests/run_tests.py
	gcc -Wall -Wextra tests/app_test.c engine/app.c engine/menu.c -Iengine -o /tmp/at && /tmp/at
	gcc -Wall -Wextra tests/menu_render.c engine/app.c engine/menu.c engine/menuview.c engine/text.c -Iengine -o /tmp/mr && /tmp/mr data/font.bin /tmp/menus.pgm
	gcc -Wall tests/text_test.c engine/text.c -Iengine -o /tmp/tt && /tmp/tt data/font.bin /tmp/out.pgm
	gcc -Wall tests/gfx_test.c engine/gfx.c -Iengine -o /tmp/gt && python3 tools/mkassets.py /tmp/a_raw.bin $(ASSETS) --raw && python3 tools/mkassets.py /tmp/a.bin $(ASSETS) && /tmp/gt /tmp/a_raw.bin /tmp/a.bin /tmp/g.ppm
	gcc tests/game_test.c engine/game.c engine/vm.c engine/gfx.c -Iengine -o /tmp/gm && python3 tools/rpy2bin.py /tmp/s.bin tests/realistic.rpy && python3 tools/mkassets.py /tmp/a.bin $(ASSETS) && /tmp/gm /tmp/s.bin /tmp/a.bin
	gcc -DVM_PAGE=96 -Wall -Wextra tests/stream_test.c engine/game.c engine/vm.c engine/gfx.c -Iengine -o /tmp/st && python3 tools/rpy2bin.py /tmp/r.bin tests/realistic.rpy && python3 tools/mkassets.py /tmp/a.bin $(ASSETS) && /tmp/st /tmp/r.bin /tmp/a.bin
	python3 tests/tools_test.py
	python3 tests/audio_test.py
	python3 tests/images_test.py
	gcc -Wall tests/config_test.c engine/config.c -Iengine -o /tmp/ct && /tmp/ct
	gcc -fsyntax-only -Wall -Wextra -Itests/stubs -Iengine source/main.c

# Сборка набором BlocksDS (SDK с совместимостью с обычными эмуляторами и DS; libnds 2.x/calico в DeSmuME даёт белый экран)
BLOCKSDS ?= /opt/blocksds/core
blocksds:
	@T=$$(ls -d $(BLOCKSDS)/sys/default_makefiles/rom_arm9* 2>/dev/null | grep -v combined | head -1); \
	if [ -z "$$T" ]; then echo "нет шаблона BlocksDS в $(BLOCKSDS)/sys/default_makefiles:"; ls $(BLOCKSDS)/sys/default_makefiles; exit 1; fi; \
	echo "шаблон BlocksDS: $$T"; cp $$T/Makefile blocksds.mk; \
	$(MAKE) -f blocksds.mk NAME=everlasting GAME_TITLE="Everlasting Summer" GAME_SUBTITLE="NDS port" GAME_AUTHOR="NDS port" GAME_ICON=icon.bmp \
	    SOURCEDIRS="source engine" INCLUDEDIRS="engine build/everlasting/embed" BINDIRS="embed" NITROFSDIR="nitrofs"

#---------------------------------------------------------------------------------
else
#---------------------------------------------------------------------------------

$(OUTPUT).nds: $(OUTPUT).elf $(GAME_ICON)
$(OUTPUT).elf: $(OFILES)

# source files depend on generated headers
$(OFILES_SOURCES) : $(HFILES)

# need to build soundbank first
$(OFILES): $(SOUNDBANK)

$(SOUNDBANK) : $(MODFILES)
	mmutil $^ -d -o$@ -hsoundbank.h

%.bin.o %_bin.h : %.bin
	@echo $(notdir $<)
	@$(bin2o)

%.pcx.o %_pcx.h : %.pcx
	@echo $(notdir $<)
	@$(bin2o)

%.s %.h: %.tga %.grit
	grit $< -fts -o$*

$(GAME_ICON): $(notdir $(ICON))
	@echo convert $(notdir $<)
	@grit $< -g -gt -gB4 -gT FF00FF -m! -p -pe 16 -fh! -ftr

-include $(DEPSDIR)/*.d

#---------------------------------------------------------------------------------------
endif
#---------------------------------------------------------------------------------------
