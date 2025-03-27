const { createApp, ref } = Vue
const { ElMessage } = ElementPlus
const { UploadFilled } = ElementPlusIconsVue

const app = createApp({
    setup() {
        const messages = ref([])
        const fileList = ref([])
        const isLoading = ref(false)
        const isTeaching = ref(false)
        const socket = io()
        let currentMessage = null

        // WebSocket事件处理
        socket.on('connect', () => {
            console.log('已连接到服务器')
        })

        socket.on('message', (data) => {
            if (!currentMessage || currentMessage.type === 'question') {
                currentMessage = {
                    type: 'teacher',
                    content: data.content
                }
                messages.value.push(currentMessage)
            } else {
                currentMessage.content += data.content
            }
            // 自动滚动到底部
            scrollToBottom()
        })

        socket.on('question', (data) => {
            currentMessage = {
                type: 'teacher',
                content: data.content,
                isQuestion: true
            }
            messages.value.push(currentMessage)
            // 自动滚动到底部
            scrollToBottom()
        })

        // 文件上传处理
        const handleSuccess = (response) => {
            isLoading.value = false
            if (response.success) {
                ElMessage.success('文件上传成功')
                isTeaching.value = true
            } else {
                ElMessage.error(response.error || '上传失败')
            }
        }

        const handleError = (error) => {
            isLoading.value = false
            ElMessage.error('文件上传失败：' + error.message)
        }

        // 停止教学
        const stopTeaching = async () => {
            try {
                const response = await fetch('/api/stop', {
                    method: 'POST'
                })
                const data = await response.json()
                
                if (data.success) {
                    ElMessage.success('已停止教学')
                    isTeaching.value = false
                } else {
                    ElMessage.error(data.error || '停止教学失败')
                }
            } catch (error) {
                ElMessage.error('停止教学时发生错误')
            }
        }

        // 自动滚动到底部
        const scrollToBottom = () => {
            setTimeout(() => {
                const container = document.querySelector('.interaction-content')
                if (container) {
                    container.scrollTop = container.scrollHeight
                }
            }, 50)
        }

        return {
            messages,
            fileList,
            isLoading,
            isTeaching,
            handleSuccess,
            handleError,
            stopTeaching
        }
    }
})

// 注册Element Plus和图标
app.use(ElementPlus)
app.component('upload-filled', UploadFilled)

// 挂载应用
app.mount('#app') 