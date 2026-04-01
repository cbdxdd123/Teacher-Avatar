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

        const videos = ref([])
        const currentVideo = ref(null)
        const currentPpt = ref(null)
        const isDark = ref(false)
        const isGeneratingVideo = ref(false)
        const videoProgress = ref(0)
        const videoProgressText = ref('准备中...')

        const refreshVideos = async () => {
            try {
                const response = await fetch('/api/videos')
                const data = await response.json()
                if (data.success) {
                    videos.value = data.videos
                    if (data.videos.length > 0 && !currentVideo.value) {
                        currentVideo.value = data.videos[0].name
                    }
                }
            } catch (error) {
                console.error('获取视频列表失败:', error)
            }
        }

        const selectVideo = (name) => {
            currentVideo.value = name
        }

        const toggleTheme = () => {
            isDark.value = !isDark.value
            document.documentElement.setAttribute('data-theme', isDark.value ? 'dark' : 'light')
            localStorage.setItem('theme', isDark.value ? 'dark' : 'light')
        }

        onMounted(() => {
            refreshVideos()
            const savedTheme = localStorage.getItem('theme')
            if (savedTheme === 'dark') {
                isDark.value = true
                document.documentElement.setAttribute('data-theme', 'dark')
            }
        })

        socket.on('connect', () => {
            console.log('已连接到服务器')
        })

        socket.on('video_progress', (data) => {
            videoProgress.value = data.progress || 0
            if (data.status === 'starting') {
                videoProgressText.value = '正在启动...'
            } else if (data.status === 'submitted') {
                videoProgressText.value = '任务已提交，等待处理...'
            } else if (data.status === 'generating') {
                videoProgressText.value = '视频生成中...'
            } else if (data.status === 'completed') {
                videoProgressText.value = '生成完成！'
            } else if (data.status === 'failed') {
                videoProgressText.value = '生成失败'
                isGeneratingVideo.value = false
                if (data.error) {
                    ElMessage.error(data.error)
                }
            }
        })

        socket.on('video_ready', (data) => {
            ElMessage.success(data.message || '视频生成完成')
            isGeneratingVideo.value = false
            refreshVideos()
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
            videoProgress.value = 0
            videoProgressText.value = '准备中...'
            try {
                const response = await fetch('/api/generate-video', {
                    method: 'POST'
                })
                const data = await response.json()
                if (!data.success) {
                    ElMessage.error(data.error || '视频生成失败')
                    isGeneratingVideo.value = false
                }
            } catch (error) {
                ElMessage.error('视频生成请求失败')
                isGeneratingVideo.value = false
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
            videos,
            currentVideo,
            currentPpt,
            isDark,
            isGeneratingVideo,
            videoProgress,
            videoProgressText,
            toggleTheme,
            refreshVideos,
            selectVideo,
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
