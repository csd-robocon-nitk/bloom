#ifndef BLOOM_GPIO_H
#define BLOOM_GPIO_H

#include <stdbool.h>

typedef enum
{
    BLOOM_GPIO_MODE_INPUT = 0,
    BLOOM_GPIO_MODE_OUTPUT = 1
} BloomGpioMode;

typedef enum
{
    BLOOM_GPIO_PULL_NONE = 0,
    BLOOM_GPIO_PULL_UP = 1,
    BLOOM_GPIO_PULL_DOWN = 2
} BloomGpioPull;

typedef struct
{
    int pin;
    BloomGpioMode mode;
    BloomGpioPull pull;
    bool initial_level;
} BloomGpioConfig;

bool bloom_gpio_init(const BloomGpioConfig *config);
bool bloom_gpio_write(int pin, bool level);
bool bloom_gpio_read(int pin, bool *level_out);

#endif
