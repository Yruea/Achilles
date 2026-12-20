#pragma once
#include <stdint.h>
typedef struct { uint32_t timeout_ms; uint32_t idle_core_mask; bool trigger_panic; } esp_task_wdt_config_t;
int esp_task_wdt_reconfigure(const esp_task_wdt_config_t*);
int esp_task_wdt_add(void*);
int esp_task_wdt_reset();
