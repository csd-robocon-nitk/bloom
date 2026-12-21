#include "bloom_gpio.h"

#include <stddef.h>
#include "driver/gpio.h"

bool bloom_gpio_init(const BloomGpioConfig *config)
{
    if (config == NULL)
        return false;

    if (!GPIO_IS_VALID_GPIO(config->pin))
        return false;

    if (config->mode != BLOOM_GPIO_MODE_INPUT &&
        config->mode != BLOOM_GPIO_MODE_OUTPUT)
        return false;

    if (config->pull != BLOOM_GPIO_PULL_NONE &&
        config->pull != BLOOM_GPIO_PULL_UP &&
        config->pull != BLOOM_GPIO_PULL_DOWN)
        return false;

    if (!GPIO_IS_VALID_OUTPUT_GPIO(config->pin) &&
        config->pull != BLOOM_GPIO_PULL_NONE)
        return false;

    gpio_num_t gpio_num = (gpio_num_t)config->pin;

    if (config->mode == BLOOM_GPIO_MODE_OUTPUT)
    {
        if (!GPIO_IS_VALID_OUTPUT_GPIO(config->pin))
            return false;

        /* Pre-load level before enabling output driver to avoid a startup glitch. */
        if (gpio_set_level(gpio_num, config->initial_level ? 1 : 0) != ESP_OK)
            return false;
    }

    gpio_config_t io_conf = {
        .pin_bit_mask = (1ULL << config->pin),
        .mode = (config->mode == BLOOM_GPIO_MODE_OUTPUT)
            ? GPIO_MODE_OUTPUT
            : GPIO_MODE_INPUT,
        .pull_up_en = (config->pull == BLOOM_GPIO_PULL_UP)
            ? GPIO_PULLUP_ENABLE
            : GPIO_PULLUP_DISABLE,
        .pull_down_en = (config->pull == BLOOM_GPIO_PULL_DOWN)
            ? GPIO_PULLDOWN_ENABLE
            : GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE
    };

    return gpio_config(&io_conf) == ESP_OK;
}

bool bloom_gpio_write(int pin, bool level)
{
    if (!GPIO_IS_VALID_OUTPUT_GPIO(pin))
        return false;

    return gpio_set_level((gpio_num_t)pin, level ? 1 : 0) == ESP_OK;
}

bool bloom_gpio_read(int pin, bool *level_out)
{
    if (level_out == NULL || !GPIO_IS_VALID_GPIO(pin))
        return false;

    *level_out = gpio_get_level((gpio_num_t)pin) != 0;
    return true;
}
