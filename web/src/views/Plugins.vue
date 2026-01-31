<template>
  <div>
    <div class="d-flex justify-space-between align-center mb-6">
      <h1 class="text-h4">插件管理</h1>
      <v-btn color="primary" prepend-icon="mdi-plus">
        安装插件
      </v-btn>
    </div>

    <v-row>
      <v-col 
        v-for="plugin in plugins" 
        :key="plugin.name"
        cols="12" sm="6" md="4"
      >
        <v-card>
          <v-card-item>
            <template v-slot:prepend>
              <v-avatar color="primary" rounded="lg">
                <v-icon>mdi-puzzle</v-icon>
              </v-avatar>
            </template>

            <v-card-title>{{ plugin.name }}</v-card-title>
            <v-card-subtitle>v{{ plugin.version }}</v-card-subtitle>

            <template v-slot:append>
              <v-switch
                v-model="plugin.enabled"
                color="primary"
                hide-details
                @change="togglePlugin(plugin)"
              ></v-switch>
            </template>
          </v-card-item>

          <v-card-text>
            {{ plugin.description }}
          </v-card-text>

          <v-card-actions>
            <v-btn 
              variant="text" 
              color="primary"
              @click="reloadPlugin(plugin)"
            >
              <v-icon start>mdi-refresh</v-icon>
              重载
            </v-btn>
            <v-btn variant="text">
              <v-icon start>mdi-cog</v-icon>
              配置
            </v-btn>
          </v-card-actions>
        </v-card>
      </v-col>
    </v-row>
  </div>
</template>

<script>
export default {
  name: 'Plugins',
  props: {
    plugins: {
      type: Array,
      default: () => []
    }
  },
  methods: {
    async togglePlugin(plugin) {
      try {
        await fetch(`/api/plugins/${plugin.name}/toggle`, { method: 'POST' })
      } catch (e) {
        console.error('切换插件失败:', e)
      }
    },
    async reloadPlugin(plugin) {
      try {
        await fetch(`/api/plugins/${plugin.name}/reload`, { method: 'POST' })
        this.$emit('reload')
      } catch (e) {
        console.error('重载插件失败:', e)
      }
    }
  }
}
</script>
