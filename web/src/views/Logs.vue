<template>
  <div>
    <div class="d-flex justify-space-between align-center mb-6">
      <h1 class="text-h4">运行日志</h1>
      <div class="d-flex gap-2">
        <v-select
          v-model="filter"
          :items="['全部', 'DEBUG', 'INFO', 'WARN', 'ERROR']"
          label="日志等级"
          density="compact"
          hide-details
          style="width: 120px"
        ></v-select>
        <v-btn variant="outlined" @click="clearLogs">清空</v-btn>
        <v-btn variant="outlined" @click="exportLogs">导出</v-btn>
      </div>
    </div>

    <v-card>
      <v-card-text 
        class="log-container" 
        ref="logContainer"
        style="background: #1E1E1E; color: #D4D4D4; font-family: 'Consolas', monospace; font-size: 13px; max-height: 500px; overflow-y: auto;"
      >
        <div 
          v-for="(log, index) in filteredLogs" 
          :key="index"
          :style="{ color: getLogColor(log.level) }"
        >
          <span class="text-medium-emphasis">[{{ log.time }}]</span>
          <span :style="{ color: getLogColor(log.level), fontWeight: 'bold' }">[{{ log.level }}]</span>
          {{ log.message }}
        </div>
        <div v-if="filteredLogs.length === 0" class="text-medium-emphasis">
          暂无日志...
        </div>
      </v-card-text>
    </v-card>
  </div>
</template>

<script>
export default {
  name: 'Logs',
  data() {
    return {
      logs: [],
      filter: '全部',
      ws: null
    }
  },
  computed: {
    filteredLogs() {
      if (this.filter === '全部') return this.logs
      return this.logs.filter(log => log.level === this.filter)
    }
  },
  mounted() {
    this.connectWebSocket()
    
    // 添加一些示例日志
    this.logs = [
      { time: '21:45:00', level: 'INFO', message: 'Maimai Bot 启动完成' },
      { time: '21:45:01', level: 'INFO', message: 'WebSocket 连接成功' },
      { time: '21:45:02', level: 'DEBUG', message: '收到消息: ping' },
      { time: '21:45:02', level: 'INFO', message: '命令执行: ping -> pong' }
    ]
  },
  beforeUnmount() {
    if (this.ws) {
      this.ws.close()
    }
  },
  methods: {
    connectWebSocket() {
      try {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
        this.ws = new WebSocket(`${protocol}//${window.location.host}/api/logs`)
        
        this.ws.onmessage = (event) => {
          const log = JSON.parse(event.data)
          this.logs.push(log)
          
          // 限制日志数量
          if (this.logs.length > 500) {
            this.logs.shift()
          }
          
          // 自动滚动到底部
          this.$nextTick(() => {
            const container = this.$refs.logContainer
            if (container) {
              container.scrollTop = container.scrollHeight
            }
          })
        }
        
        this.ws.onerror = (e) => {
          console.error('WebSocket 错误:', e)
        }
      } catch (e) {
        console.error('WebSocket 连接失败:', e)
      }
    },
    getLogColor(level) {
      const colors = {
        'DEBUG': '#6A9955',
        'INFO': '#D4D4D4',
        'WARN': '#DCDCAA',
        'WARNING': '#DCDCAA',
        'ERROR': '#F14C4C'
      }
      return colors[level] || '#D4D4D4'
    },
    clearLogs() {
      this.logs = []
    },
    exportLogs() {
      const content = this.logs.map(l => `[${l.time}] [${l.level}] ${l.message}`).join('\n')
      const blob = new Blob([content], { type: 'text/plain' })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `maimai-bot-logs-${new Date().toISOString().slice(0, 10)}.txt`
      a.click()
      URL.revokeObjectURL(url)
    }
  }
}
</script>

<style scoped>
.log-container {
  white-space: pre-wrap;
  word-break: break-all;
}
</style>
