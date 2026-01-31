<template>
  <div>
    <h1 class="text-h4 mb-6">配置中心</h1>

    <v-row>
      <!-- 连接设置 -->
      <v-col cols="12" md="6">
        <v-card>
          <v-card-title>
            <v-icon start>mdi-connection</v-icon>
            连接设置
          </v-card-title>
          <v-card-text>
            <v-text-field
              v-model="localConfig.onebot.url"
              label="OneBot WebSocket 地址"
              placeholder="ws://127.0.0.1:3001"
            ></v-text-field>

            <v-text-field
              v-model="localConfig.onebot.access_token"
              label="Access Token"
              type="password"
              placeholder="可选"
            ></v-text-field>
          </v-card-text>
        </v-card>
      </v-col>

      <!-- API 设置 -->
      <v-col cols="12" md="6">
        <v-card>
          <v-card-title>
            <v-icon start>mdi-api</v-icon>
            API 设置
          </v-card-title>
          <v-card-text>
            <v-text-field
              label="水鱼查分器 API"
              model-value="https://www.diving-fish.com/api/maimaidxprober"
              readonly
              disabled
            ></v-text-field>

            <v-text-field
              label="落雪查分器 API"
              model-value="https://maimai.lxns.net/api/v0"
              readonly
              disabled
            ></v-text-field>
          </v-card-text>
        </v-card>
      </v-col>

      <!-- 渲染设置 -->
      <v-col cols="12" md="6">
        <v-card>
          <v-card-title>
            <v-icon start>mdi-image</v-icon>
            渲染设置
          </v-card-title>
          <v-card-text>
            <v-select
              v-model="localConfig.render.quality"
              label="B50 图片质量"
              :items="['high', 'medium', 'low']"
            ></v-select>

            <v-switch
              v-model="localConfig.render.cache_covers"
              label="启用封面缓存"
              color="primary"
            ></v-switch>
          </v-card-text>
        </v-card>
      </v-col>

      <!-- 日志设置 -->
      <v-col cols="12" md="6">
        <v-card>
          <v-card-title>
            <v-icon start>mdi-text-box-outline</v-icon>
            日志设置
          </v-card-title>
          <v-card-text>
            <v-select
              v-model="localConfig.log_level"
              label="日志级别"
              :items="['DEBUG', 'INFO', 'WARNING', 'ERROR']"
            ></v-select>
          </v-card-text>
        </v-card>
      </v-col>
    </v-row>

    <div class="d-flex justify-end mt-6 gap-2">
      <v-btn variant="text" @click="resetConfig">重置</v-btn>
      <v-btn color="primary" @click="saveConfig">保存配置</v-btn>
    </div>
  </div>
</template>

<script>
export default {
  name: 'Config',
  props: {
    config: {
      type: Object,
      default: () => ({})
    }
  },
  data() {
    return {
      localConfig: {
        onebot: { url: '', access_token: '' },
        render: { quality: 'high', cache_covers: true },
        log_level: 'INFO'
      }
    }
  },
  watch: {
    config: {
      immediate: true,
      handler(val) {
        this.localConfig = JSON.parse(JSON.stringify(val || this.localConfig))
      }
    }
  },
  methods: {
    async saveConfig() {
      try {
        await fetch('/api/config', {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(this.localConfig)
        })
        alert('配置已保存')
      } catch (e) {
        console.error('保存失败:', e)
      }
    },
    resetConfig() {
      this.localConfig = JSON.parse(JSON.stringify(this.config))
    }
  }
}
</script>
