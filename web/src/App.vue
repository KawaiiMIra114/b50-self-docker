<template>
  <v-app>
    <v-navigation-drawer permanent>
      <v-list-item
        prepend-icon="mdi-robot"
        title="Maimai Bot"
        subtitle="管理后台"
      ></v-list-item>

      <v-divider></v-divider>

      <v-list density="compact" nav>
        <v-list-item
          v-for="item in navItems"
          :key="item.title"
          :prepend-icon="item.icon"
          :title="item.title"
          :value="item.value"
          :active="currentView === item.value"
          @click="currentView = item.value"
          color="primary"
        ></v-list-item>
      </v-list>

      <template v-slot:append>
        <div class="pa-2">
          <v-chip :color="isOnline ? 'success' : 'error'" size="small">
            {{ isOnline ? '在线' : '离线' }}
          </v-chip>
        </div>
      </template>
    </v-navigation-drawer>

    <v-main>
      <v-container fluid>
        <Dashboard v-if="currentView === 'dashboard'" :stats="stats" />
        <Plugins v-else-if="currentView === 'plugins'" :plugins="plugins" />
        <Config v-else-if="currentView === 'config'" :config="config" />
        <Logs v-else-if="currentView === 'logs'" />
      </v-container>
    </v-main>
  </v-app>
</template>

<script>
import Dashboard from './views/Dashboard.vue'
import Plugins from './views/Plugins.vue'
import Config from './views/Config.vue'
import Logs from './views/Logs.vue'

export default {
  name: 'App',
  components: { Dashboard, Plugins, Config, Logs },
  data() {
    return {
      currentView: 'dashboard',
      isOnline: false,
      stats: {
        users: 0,
        messages: 0,
        errors: 0,
        uptime: '0h 0m'
      },
      plugins: [],
      config: {},
      navItems: [
        { title: '仪表盘', icon: 'mdi-view-dashboard', value: 'dashboard' },
        { title: '插件管理', icon: 'mdi-puzzle', value: 'plugins' },
        { title: '配置中心', icon: 'mdi-cog', value: 'config' },
        { title: '运行日志', icon: 'mdi-text-box-outline', value: 'logs' }
      ]
    }
  },
  async mounted() {
    await this.fetchStatus()
    await this.fetchPlugins()
    await this.fetchConfig()
    
    // 定时刷新状态
    setInterval(() => this.fetchStatus(), 5000)
  },
  methods: {
    async fetchStatus() {
      try {
        const res = await fetch('/api/status')
        const data = await res.json()
        this.isOnline = data.online
      } catch (e) {
        console.error('获取状态失败:', e)
      }
    },
    async fetchPlugins() {
      try {
        const res = await fetch('/api/plugins')
        this.plugins = await res.json()
      } catch (e) {
        console.error('获取插件失败:', e)
      }
    },
    async fetchConfig() {
      try {
        const res = await fetch('/api/config')
        this.config = await res.json()
      } catch (e) {
        console.error('获取配置失败:', e)
      }
    }
  }
}
</script>

<style>
body {
  font-family: 'Inter', sans-serif;
}
</style>
