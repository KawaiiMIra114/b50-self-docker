<template>
  <div>
    <h1 class="text-h4 mb-6">仪表盘概览</h1>
    <p class="text-body-2 text-medium-emphasis mb-6">欢迎回来，今日系统运行平稳。</p>

    <!-- 统计卡片 -->
    <v-row>
      <v-col cols="12" sm="6" md="3">
        <v-card>
          <v-card-text class="d-flex align-center">
            <v-avatar color="primary" class="mr-4">
              <v-icon>mdi-account-group</v-icon>
            </v-avatar>
            <div>
              <div class="text-body-2 text-medium-emphasis">当前用户数</div>
              <div class="text-h4 font-weight-bold">{{ stats.users }}</div>
            </div>
          </v-card-text>
        </v-card>
      </v-col>

      <v-col cols="12" sm="6" md="3">
        <v-card>
          <v-card-text class="d-flex align-center">
            <v-avatar color="secondary" class="mr-4">
              <v-icon>mdi-message-text</v-icon>
            </v-avatar>
            <div>
              <div class="text-body-2 text-medium-emphasis">今日消息量</div>
              <div class="text-h4 font-weight-bold">{{ stats.messages }}</div>
            </div>
          </v-card-text>
        </v-card>
      </v-col>

      <v-col cols="12" sm="6" md="3">
        <v-card>
          <v-card-text class="d-flex align-center">
            <v-avatar color="error" class="mr-4">
              <v-icon>mdi-alert-circle</v-icon>
            </v-avatar>
            <div>
              <div class="text-body-2 text-medium-emphasis">今日错误</div>
              <div class="text-h4 font-weight-bold">{{ stats.errors }}</div>
            </div>
          </v-card-text>
        </v-card>
      </v-col>

      <v-col cols="12" sm="6" md="3">
        <v-card>
          <v-card-text class="d-flex align-center">
            <v-avatar color="info" class="mr-4">
              <v-icon>mdi-clock-outline</v-icon>
            </v-avatar>
            <div>
              <div class="text-body-2 text-medium-emphasis">运行时长</div>
              <div class="text-h4 font-weight-bold">{{ stats.uptime }}</div>
            </div>
          </v-card-text>
        </v-card>
      </v-col>
    </v-row>

    <!-- 活动图表 -->
    <v-row class="mt-4">
      <v-col cols="12">
        <v-card>
          <v-card-title>本周消息活跃度</v-card-title>
          <v-card-subtitle>过去7天的消息流量趋势</v-card-subtitle>
          <v-card-text>
            <div style="height: 300px; display: flex; align-items: flex-end; gap: 8px;">
              <div 
                v-for="(value, index) in activityData" 
                :key="index"
                :style="{
                  flex: 1,
                  height: (value / maxActivity * 100) + '%',
                  background: 'linear-gradient(to top, #596429, #8B9A4B)',
                  borderRadius: '8px 8px 0 0',
                  minHeight: '20px'
                }"
              ></div>
            </div>
            <div class="d-flex justify-space-between mt-2 text-caption text-medium-emphasis">
              <span>周一</span>
              <span>周二</span>
              <span>周三</span>
              <span>周四</span>
              <span>周五</span>
              <span>周六</span>
              <span>周日</span>
            </div>
          </v-card-text>
        </v-card>
      </v-col>
    </v-row>
  </div>
</template>

<script>
export default {
  name: 'Dashboard',
  props: {
    stats: {
      type: Object,
      default: () => ({ users: 0, messages: 0, errors: 0, uptime: '0h 0m' })
    }
  },
  data() {
    return {
      activityData: [120, 200, 180, 250, 300, 280, 220]
    }
  },
  computed: {
    maxActivity() {
      return Math.max(...this.activityData) || 1
    }
  }
}
</script>
