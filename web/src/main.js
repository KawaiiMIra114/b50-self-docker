import { createApp } from 'vue'
import App from './App.vue'

// Vuetify
import 'vuetify/styles'
import { createVuetify } from 'vuetify'
import * as components from 'vuetify/components'
import * as directives from 'vuetify/directives'
import '@mdi/font/css/materialdesignicons.css'

// 自定义主题 (橄榄绿 Material You)
const oliveMaterialYou = {
    dark: false,
    colors: {
        primary: '#596429',
        'primary-darken-1': '#3d4518',
        secondary: '#8B9A4B',
        'secondary-darken-1': '#6b7739',
        accent: '#E8EDD8',
        error: '#BA1A1A',
        success: '#2E7D32',
        warning: '#FF9800',
        info: '#2196F3',
        background: '#FAFAFA',
        surface: '#FFFFFF',
        'surface-variant': '#F0F0F0',
        'on-primary': '#FFFFFF',
        'on-secondary': '#FFFFFF',
        'on-surface': '#1C1B1F',
        'on-background': '#1C1B1F',
    }
}

const vuetify = createVuetify({
    components,
    directives,
    theme: {
        defaultTheme: 'oliveMaterialYou',
        themes: {
            oliveMaterialYou
        }
    },
    defaults: {
        VBtn: {
            rounded: 'lg',
            elevation: 0
        },
        VCard: {
            rounded: 'xl',
            elevation: 1
        },
        VTextField: {
            variant: 'outlined',
            density: 'comfortable'
        }
    }
})

createApp(App).use(vuetify).mount('#app')
