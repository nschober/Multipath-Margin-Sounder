/* ESP-IDF 5.4.2. Deliberately measures ESP-NOW link margins, not CSI. */
#include <inttypes.h>
#include <string.h>
#include "esp_event.h"
#include "esp_log.h"
#include "esp_netif.h"
#include "esp_now.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "esp_wifi_types.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"
#include "nvs_flash.h"

#ifndef CONFIG_LM_ROLE_TX
/* Kconfig omits a disabled boolean symbol from sdkconfig. */
#define CONFIG_LM_ROLE_TX 0
#endif

#define MAGIC 0x4c4d5331u
#define SAMPLES_PER_CONDITION 12
#define SAMPLE_SPACING_MS 25
static const uint8_t node_a_mac[ESP_NOW_ETH_ALEN] = {0x4c,0xc3,0x82,0x28,0x3a,0x40};
static const uint8_t node_b_mac[ESP_NOW_ETH_ALEN] = {0x4c,0xc3,0x82,0x15,0x79,0x5c};
typedef struct __attribute__((packed)) {
    uint32_t magic; uint16_t condition; uint16_t sequence;
    uint8_t rate_id; uint8_t power_quarter_dbm; uint64_t tx_time_us;
} probe_t;
typedef struct {
    probe_t probe;
    int8_t rssi;
    int8_t noise;
    int64_t rx_time_us;
} rx_event_t;
#if CONFIG_LM_ROLE_TX
typedef struct { wifi_phy_rate_t rate; const char *name; } rate_profile_t;
static const rate_profile_t rates[] = {
    {WIFI_PHY_RATE_1M_L, "1M_L"}, {WIFI_PHY_RATE_11M_L, "11M_L"},
    {WIFI_PHY_RATE_6M, "6M"}, {WIFI_PHY_RATE_24M, "24M"},
};
/* Public API mapping: 8,34,52,72 map to 2,8,13,18 dBm. */
static const int8_t powers[] = {8,34,52,72};
#endif
static const uint8_t *peer_mac = CONFIG_LM_ROLE_TX ? node_b_mac : node_a_mac;
static volatile uint32_t tx_ok, tx_fail;
static volatile bool send_done;
static QueueHandle_t rx_queue;

static void send_cb(const uint8_t *mac, esp_now_send_status_t status) {
    (void)mac; if (status == ESP_NOW_SEND_SUCCESS) tx_ok++; else tx_fail++;
    send_done = true;
}
static void recv_cb(const esp_now_recv_info_t *info, const uint8_t *data, int len) {
    if (len != sizeof(probe_t)) return;
    if (!info->src_addr || memcmp(info->src_addr, peer_mac, ESP_NOW_ETH_ALEN)) return;
    rx_event_t event = {0};
    memcpy(&event.probe, data, sizeof(event.probe));
    if (event.probe.magic != MAGIC) return;
    event.rssi = info->rx_ctrl ? info->rx_ctrl->rssi : 127;
    event.noise = info->rx_ctrl ? info->rx_ctrl->noise_floor : 127;
    event.rx_time_us = esp_timer_get_time();
    /* Callbacks run in the Wi-Fi task; never block or write UART here. */
    (void)xQueueSend(rx_queue, &event, 0);
}
static void logger_task(void *arg) {
    (void)arg;
    rx_event_t event;
    for (;;) {
        if (xQueueReceive(rx_queue, &event, portMAX_DELAY) == pdTRUE) {
            printf("RX,%" PRIi64 ",%u,%u,%u,%u,%d,%d\n", event.rx_time_us,
                   event.probe.condition, event.probe.sequence, event.probe.rate_id,
                   event.probe.power_quarter_dbm, event.rssi, event.noise);
        }
    }
}
static void wifi_init(void) {
    esp_err_t nvs = nvs_flash_init();
    if (nvs == ESP_ERR_NVS_NO_FREE_PAGES || nvs == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase()); nvs = nvs_flash_init();
    }
    ESP_ERROR_CHECK(nvs); ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&cfg));
    ESP_ERROR_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM));
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_wifi_start());
    ESP_ERROR_CHECK(esp_wifi_set_ps(WIFI_PS_NONE));
    ESP_ERROR_CHECK(esp_wifi_set_channel(CONFIG_LM_CHANNEL, WIFI_SECOND_CHAN_NONE));
    ESP_ERROR_CHECK(esp_now_init());
    esp_now_peer_info_t peer = {0};
    memcpy(peer.peer_addr, peer_mac, ESP_NOW_ETH_ALEN);
    peer.channel = CONFIG_LM_CHANNEL; peer.ifidx = WIFI_IF_STA;
    ESP_ERROR_CHECK(esp_now_add_peer(&peer));
    ESP_ERROR_CHECK(esp_now_register_recv_cb(recv_cb));
    ESP_ERROR_CHECK(esp_now_register_send_cb(send_cb));
}
#if CONFIG_LM_ROLE_TX
static void transmitter_task(void *arg) {
    (void)arg; uint16_t condition = 0, sequence = 0;
    printf("META,role=tx,channel=%d,mac=4c:c3:82:28:3a:40\n", CONFIG_LM_CHANNEL);
    for (;;) for (size_t ri=0; ri<4; ++ri) for (size_t pi=0; pi<4; ++pi) {
        ESP_ERROR_CHECK(esp_wifi_config_espnow_rate(WIFI_IF_STA, rates[ri].rate));
        ESP_ERROR_CHECK(esp_wifi_set_max_tx_power(powers[pi]));
        vTaskDelay(pdMS_TO_TICKS(40));
        uint32_t ok0=tx_ok, fail0=tx_fail;
        printf("PROFILE,%" PRIi64 ",%u,%s,%d\n", esp_timer_get_time(), condition, rates[ri].name, powers[pi]);
        for (uint16_t s=0; s<SAMPLES_PER_CONDITION; ++s) {
            probe_t p={.magic=MAGIC,.condition=condition,.sequence=sequence++,
                .rate_id=(uint8_t)ri,.power_quarter_dbm=(uint8_t)powers[pi],
                .tx_time_us=(uint64_t)esp_timer_get_time()};
            send_done = false;
            esp_err_t err=esp_now_send(peer_mac,(const uint8_t *)&p,sizeof(p));
            printf("TX,%" PRIi64 ",%u,%u,%s,%d,%s\n",esp_timer_get_time(),
                   condition,p.sequence,rates[ri].name,powers[pi],esp_err_to_name(err));
            /* One outstanding send makes delivery callbacks unambiguous. */
            for (int wait_ms = 0; err == ESP_OK && !send_done && wait_ms < 100; ++wait_ms) {
                vTaskDelay(pdMS_TO_TICKS(1));
            }
            vTaskDelay(pdMS_TO_TICKS(SAMPLE_SPACING_MS));
        }
        vTaskDelay(pdMS_TO_TICKS(80));
        printf("SUMMARY,%" PRIi64 ",%u,%" PRIu32 ",%" PRIu32 "\n",
               esp_timer_get_time(),condition,tx_ok-ok0,tx_fail-fail0);
        condition++;
    }
}
#endif
void app_main(void) {
    rx_queue = xQueueCreate(32, sizeof(rx_event_t));
    assert(rx_queue);
    wifi_init();
    xTaskCreate(logger_task,"lm_log",4096,NULL,4,NULL);
#if CONFIG_LM_ROLE_TX
    xTaskCreate(transmitter_task,"lm_tx",4096,NULL,4,NULL);
#else
    printf("META,role=rx,channel=%d,mac=4c:c3:82:15:79:5c\n", CONFIG_LM_CHANNEL);
#endif
}
