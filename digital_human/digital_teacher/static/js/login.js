const { createApp, ref, onMounted } = Vue
const { ElMessage } = ElementPlus
const { Monitor, User, Lock, View, Hide, Moon, Sunny } = ElementPlusIconsVue

const app = createApp({
    setup() {
        const loginFormRef = ref(null)
        const loginForm = ref({
            username: '',
            password: '',
            rememberMe: false
        })
        const passwordVisible = ref(false)
        const isLoading = ref(false)
        const isDark = ref(false)

        // 表单验证规则
        const loginRules = {
            username: [
                { required: true, message: '请输入账号', trigger: 'blur' },
                { min: 6, max: 20, message: '账号长度应为6-20位', trigger: 'blur' },
                { pattern: /^[a-zA-Z0-9]+$/, message: '账号只能包含字母和数字', trigger: 'blur' }
            ],
            password: [
                { required: true, message: '请输入密码', trigger: 'blur' },
                { min: 6, max: 20, message: '密码长度应为6-20位', trigger: 'blur' }
            ]
        }

        // 主题切换
        const toggleTheme = () => {
            isDark.value = !isDark.value
            document.documentElement.setAttribute('data-theme', isDark.value ? 'dark' : 'light')
            localStorage.setItem('theme', isDark.value ? 'dark' : 'light')
        }

        // 处理登录
        const handleLogin = async () => {
            if (!loginFormRef.value) return

            try {
                await loginFormRef.value.validate()
                
                isLoading.value = true
                
                // 调用后端登录接口
                const response = await fetch('/api/login', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({
                        username: loginForm.value.username,
                        password: loginForm.value.password
                    })
                })
                
                const data = await response.json()
                
                if (data.success) {
                    ElMessage.success('登录成功')
                    
                    // 记住我功能 - 保存账号和密码
                    if (loginForm.value.rememberMe) {
                        localStorage.setItem('savedUsername', loginForm.value.username)
                        localStorage.setItem('savedPassword', loginForm.value.password)
                    } else {
                        localStorage.removeItem('savedUsername')
                        localStorage.removeItem('savedPassword')
                    }
                    
                    // 跳转到主页面
                    window.location.replace('/')
                } else {
                    ElMessage.error(data.error || '账号或密码错误')
                    // 添加错误动画
                    const container = document.querySelector('.login-container')
                    container.classList.add('error-shake')
                    setTimeout(() => {
                        container.classList.remove('error-shake')
                    }, 500)
                }
                isLoading.value = false
            } catch (error) {
                console.log('登录失败:', error)
                ElMessage.error('登录请求失败')
                isLoading.value = false
            }
        }

        // 页面加载时检查主题和记住的账号
        onMounted(() => {
            // 检查主题
            const savedTheme = localStorage.getItem('theme')
            if (savedTheme === 'dark') {
                isDark.value = true
                document.documentElement.setAttribute('data-theme', 'dark')
            }
            
            // 检查记住的账号和密码
            const savedUsername = localStorage.getItem('savedUsername')
            const savedPassword = localStorage.getItem('savedPassword')
            if (savedUsername && savedPassword) {
                loginForm.value.username = savedUsername
                loginForm.value.password = savedPassword
                loginForm.value.rememberMe = true
            }
        })

        return {
            loginFormRef,
            loginForm,
            loginRules,
            passwordVisible,
            isLoading,
            isDark,
            toggleTheme,
            handleLogin,
            Monitor,
            User,
            Lock,
            View,
            Hide,
            Moon,
            Sunny
        }
    }
})

app.use(ElementPlus)
app.component('monitor', Monitor)
app.component('user', User)
app.component('lock', Lock)
app.component('view', View)
app.component('hide', Hide)
app.component('moon', Moon)
app.component('sunny', Sunny)

app.mount('#app')
