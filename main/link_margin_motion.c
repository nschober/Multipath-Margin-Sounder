/* ESP-IDF 5.4.2. Reciprocal ESP-NOW link-margin experiment, not CSI. */
#include <inttypes.h>
#include <string.h>
#include "esp_event.h"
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
#define CONFIG_LM_ROLE_TX 0
#endif
#define MAGIC 0x4c4d5332u
#define SAMPLES_PER_CONDITION 12
#define SAMPLE_SPACING_MS 25
#define REPLY_TIMEOUT_MS 120
enum { FRAME_PROBE = 1, FRAME_REPLY = 2 };
static const uint8_t node_a_mac[ESP_NOW_ETH_ALEN] = {0x4c,0xc3,0x82,0x28,0x3a,0x40};
static const uint8_t node_b_mac[ESP_NOW_ETH_ALEN] = {0x4c,0xc3,0x82,0x15,0x79,0x5c};
typedef struct __attribute__((packed)) {
    uint32_t magic; uint16_t condition; uint16_t sequence;
    uint8_t type; uint8_t rate_id; uint8_t power_quarter_dbm; uint64_t tx_time_us;
} frame_t;
typedef struct { frame_t frame; int8_t rssi; int8_t noise; int64_t rx_time_us; } rx_event_t;
typedef struct { wifi_phy_rate_t rate; const char *name; } rate_profile_t;
static const rate_profile_t rates[] = {{WIFI_PHY_RATE_1M_L,"1M_L"},{WIFI_PHY_RATE_11M_L,"11M_L"},{WIFI_PHY_RATE_6M,"6M"},{WIFI_PHY_RATE_24M,"24M"}};
#if CONFIG_LM_ROLE_TX
/* Public API values in 0.25 dBm units: 2, 8, 13, 18 dBm. */
static const int8_t powers[] = {8,34,52,72};
#endif
static const uint8_t *peer_mac = CONFIG_LM_ROLE_TX ? node_b_mac : node_a_mac;
static QueueHandle_t log_queue;
#if !CONFIG_LM_ROLE_TX
static QueueHandle_t reply_queue;
#endif
static volatile bool send_done, reply_seen;
static volatile uint16_t reply_condition, reply_sequence;

static const char *direction_for(const frame_t *frame) {
#if CONFIG_LM_ROLE_TX
    return frame->type == FRAME_REPLY ? "BA" : "INVALID";
#else
    return frame->type == FRAME_PROBE ? "AB" : "INVALID";
#endif
}
static void send_cb(const uint8_t *mac, esp_now_send_status_t status) {
    (void)mac; (void)status; send_done = true;
}
static void recv_cb(const esp_now_recv_info_t *info, const uint8_t *data, int len) {
    if (len != sizeof(frame_t) || !info->src_addr || memcmp(info->src_addr, peer_mac, ESP_NOW_ETH_ALEN)) return;
    rx_event_t event = {0}; memcpy(&event.frame, data, sizeof(event.frame));
    if (event.frame.magic != MAGIC) return;
    event.rssi = info->rx_ctrl ? info->rx_ctrl->rssi : 127;
    event.noise = info->rx_ctrl ? info->rx_ctrl->noise_floor : 127;
    event.rx_time_us = esp_timer_get_time();
    /* Wi-Fi callbacks neither print nor retune the radio. */
    (void)xQueueSend(log_queue, &event, 0);
#if CONFIG_LM_ROLE_TX
    if (event.frame.type == FRAME_REPLY) { reply_condition=event.frame.condition; reply_sequence=event.frame.sequence; reply_seen=true; }
#else
    if (event.frame.type == FRAME_PROBE) (void)xQueueSend(reply_queue, &event, 0);
#endif
}
static void logger_task(void *arg) {
    (void)arg; rx_event_t event;
    for (;;) if (xQueueReceive(log_queue, &event, portMAX_DELAY) == pdTRUE)
        printf("RX,%s,%" PRIi64 ",%u,%u,%u,%u,%d,%d\n", direction_for(&event.frame), event.rx_time_us,
               event.frame.condition, event.frame.sequence, event.frame.rate_id, event.frame.power_quarter_dbm, event.rssi, event.noise);
}
static esp_err_t apply_profile(uint8_t rate_id, uint8_t power) {
    if (rate_id >= 4) return ESP_ERR_INVALID_ARG;
    esp_err_t err = esp_wifi_config_espnow_rate(WIFI_IF_STA, rates[rate_id].rate);
    if (err != ESP_OK) return err;
    return esp_wifi_set_max_tx_power((int8_t)power);
}
static void wifi_init(void) {
    esp_err_t nvs=nvs_flash_init();
    if (nvs==ESP_ERR_NVS_NO_FREE_PAGES || nvs==ESP_ERR_NVS_NEW_VERSION_FOUND) { ESP_ERROR_CHECK(nvs_flash_erase()); nvs=nvs_flash_init(); }
    ESP_ERROR_CHECK(nvs); ESP_ERROR_CHECK(esp_netif_init()); ESP_ERROR_CHECK(esp_event_loop_create_default());
    wifi_init_config_t cfg=WIFI_INIT_CONFIG_DEFAULT(); ESP_ERROR_CHECK(esp_wifi_init(&cfg));
    ESP_ERROR_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM)); ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_wifi_start()); ESP_ERROR_CHECK(esp_wifi_set_ps(WIFI_PS_NONE));
    ESP_ERROR_CHECK(esp_wifi_set_channel(CONFIG_LM_CHANNEL,WIFI_SECOND_CHAN_NONE)); ESP_ERROR_CHECK(esp_now_init());
    esp_now_peer_info_t peer={0}; memcpy(peer.peer_addr,peer_mac,ESP_NOW_ETH_ALEN); peer.channel=CONFIG_LM_CHANNEL; peer.ifidx=WIFI_IF_STA;
    ESP_ERROR_CHECK(esp_now_add_peer(&peer)); ESP_ERROR_CHECK(esp_now_register_recv_cb(recv_cb)); ESP_ERROR_CHECK(esp_now_register_send_cb(send_cb));
}
#if CONFIG_LM_ROLE_TX
static void coordinator_task(void *arg) {
    (void)arg; uint16_t condition=0, sequence=0;
    printf("META,protocol=reciprocal-v2,role=coordinator,channel=%d,mac=4c:c3:82:28:3a:40\n",CONFIG_LM_CHANNEL);
    for (;;) for (uint8_t ri=0;ri<4;++ri) for (uint8_t pi=0;pi<4;++pi) {
        ESP_ERROR_CHECK(apply_profile(ri,(uint8_t)powers[pi])); vTaskDelay(pdMS_TO_TICKS(20));
        uint16_t replies=0,timeouts=0; printf("PROFILE,%" PRIi64 ",%u,%s,%d\n",esp_timer_get_time(),condition,rates[ri].name,powers[pi]);
        for (uint16_t sample=0;sample<SAMPLES_PER_CONDITION;++sample) {
            frame_t frame={.magic=MAGIC,.condition=condition,.sequence=sequence++,.type=FRAME_PROBE,.rate_id=ri,.power_quarter_dbm=(uint8_t)powers[pi],.tx_time_us=(uint64_t)esp_timer_get_time()};
            reply_seen=false; send_done=false;
            esp_err_t err=esp_now_send(peer_mac,(const uint8_t *)&frame,sizeof(frame));
            printf("TX,AB,%" PRIi64 ",%u,%u,%s,%d,%s\n",esp_timer_get_time(),condition,frame.sequence,rates[ri].name,powers[pi],esp_err_to_name(err));
            for (int waited=0;err==ESP_OK && !send_done && waited<REPLY_TIMEOUT_MS;++waited) vTaskDelay(pdMS_TO_TICKS(1));
            for (int waited=0;err==ESP_OK && !reply_seen && waited<REPLY_TIMEOUT_MS;++waited) vTaskDelay(pdMS_TO_TICKS(1));
            if (reply_seen && reply_condition==condition && reply_sequence==frame.sequence) replies++; else timeouts++;
            vTaskDelay(pdMS_TO_TICKS(SAMPLE_SPACING_MS));
        }
        printf("SUMMARY,%" PRIi64 ",%u,%u,%u\n",esp_timer_get_time(),condition,replies,timeouts); condition++;
    }
}
#else
static void responder_task(void *arg) {
    (void)arg; rx_event_t request;
    printf("META,protocol=reciprocal-v2,role=responder,channel=%d,mac=4c:c3:82:15:79:5c\n",CONFIG_LM_CHANNEL);
    for (;;) if (xQueueReceive(reply_queue,&request,portMAX_DELAY)==pdTRUE) {
        ESP_ERROR_CHECK(apply_profile(request.frame.rate_id,request.frame.power_quarter_dbm)); vTaskDelay(pdMS_TO_TICKS(2));
        frame_t reply=request.frame; reply.type=FRAME_REPLY; reply.tx_time_us=(uint64_t)esp_timer_get_time(); send_done=false;
        esp_err_t err=esp_now_send(peer_mac,(const uint8_t *)&reply,sizeof(reply));
        printf("TX,BA,%" PRIi64 ",%u,%u,%s,%d,%s\n",esp_timer_get_time(),reply.condition,reply.sequence,rates[reply.rate_id].name,reply.power_quarter_dbm,esp_err_to_name(err));
        for (int waited=0;err==ESP_OK && !send_done && waited<REPLY_TIMEOUT_MS;++waited) vTaskDelay(pdMS_TO_TICKS(1));
    }
}
#endif
void app_main(void) {
    log_queue=xQueueCreate(32,sizeof(rx_event_t)); assert(log_queue);
#if !CONFIG_LM_ROLE_TX
    reply_queue=xQueueCreate(16,sizeof(rx_event_t)); assert(reply_queue);
#endif
    wifi_init(); xTaskCreate(logger_task,"lm_log",4096,NULL,4,NULL);
#if CONFIG_LM_ROLE_TX
    xTaskCreate(coordinator_task,"lm_coord",4096,NULL,4,NULL);
#else
    xTaskCreate(responder_task,"lm_reply",4096,NULL,4,NULL);
#endif
}
