const { createApp, ref, onMounted } = Vue
const { ElMessage } = ElementPlus
const { UploadFilled, VideoPlay, VideoCamera, Refresh, Moon, Sunny, Monitor, Document } = ElementPlusIconsVue

const app = createApp({
    setup() {
        const messages = ref([])
        const fileList = ref([])
        const isLoading = ref(false)
        const socket = io()
        let currentMessage = null

        const currentVideo = ref('teaching_video-r.mp4')
        const currentPpt = ref(null)
        const isDark = ref(false)
        const isGeneratingVideo = ref(false)
        const videoTimestamp = ref(Date.now())

        const refreshVideo = () => {
            videoTimestamp.value = Date.now()
        }

        const toggleTheme = () => {
            isDark.value = !isDark.value
            document.documentElement.setAttribute('data-theme', isDark.value ? 'dark' : 'light')
            localStorage.setItem('theme', isDark.value ? 'dark' : 'light')
        }

        onMounted(() => {
            const savedTheme = localStorage.getItem('theme')
            if (savedTheme === 'dark') {
                isDark.value = true
                document.documentElement.setAttribute('data-theme', 'dark')
            }
        })

        socket.on('connect', () => {
            console.log('已连接到服务器')
        })

        socket.on('video_ready', (data) => {
            ElMessage.success(data.message || '视频生成完成')
            isGeneratingVideo.value = false
            refreshVideo()
        })

        socket.on('video_progress', (data) => {
            if (data.status === 'completed') {
                isGeneratingVideo.value = false
            } else if (data.status === 'failed') {
                isGeneratingVideo.value = false
                if (data.error) {
                    ElMessage.error(data.error)
                }
            }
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
            scrollToBottom()
        })

        socket.on('question', (data) => {
            currentMessage = {
                type: 'teacher',
                content: data.content,
                isQuestion: true
            }
            messages.value.push(currentMessage)
            scrollToBottom()
        })

        const generateVideo = async () => {
            if (isGeneratingVideo.value) return
            isGeneratingVideo.value = true
            let timeoutId = setTimeout(() => {
                isGeneratingVideo.value = false
            }, 300000)
            try {
                const response = await fetch('/api/generate-video', {
                    method: 'POST'
                })
                const data = await response.json()
                if (!data.success) {
                    ElMessage.error(data.error || '视频生成失败')
                    isGeneratingVideo.value = false
                    clearTimeout(timeoutId)
                } else {
                    socket.once('video_ready', () => {
                        clearTimeout(timeoutId)
                    })
                    socket.once('video_progress', (data) => {
                        if (data.status === 'completed' || data.status === 'failed') {
                            clearTimeout(timeoutId)
                        }
                    });
                }
            } catch (error) {
                ElMessage.error('视频生成请求失败')
                isGeneratingVideo.value = false
                clearTimeout(timeoutId)
            }
        }

        const handleSuccess = (response) => {
            isLoading.value = false
            if (response.success) {
                ElMessage.success('文件上传成功')
                if (response.filename) {
                    currentPpt.value = response.filename
                }
            } else {
                ElMessage.error(response.error || '上传失败')
            }
        }

        const handleError = (error) => {
            isLoading.value = false
            ElMessage.error('文件上传失败：' + error.message)
        }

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
            currentVideo,
            currentPpt,
            isDark,
            isGeneratingVideo,
            videoTimestamp,
            toggleTheme,
            refreshVideo,
            generateVideo,
            handleSuccess,
            handleError,
            VideoPlay,
            VideoCamera,
            Refresh,
            Moon,
            Sunny
        }
    }
})

app.use(ElementPlus)
app.component('upload-filled', UploadFilled)
app.component('video-play', VideoPlay)
app.component('video-camera', VideoCamera)
app.component('refresh', Refresh)
app.component('moon', Moon)
app.component('sunny', Sunny)
app.component('monitor', Monitor)
app.component('document', Document)

app.mount('#app')
