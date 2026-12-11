idf_component_register(SRCS "link_margin_motion.c"
                       INCLUDE_DIRS "."
                       REQUIRES esp_wifi esp_event esp_netif esp_timer nvs_flash)
