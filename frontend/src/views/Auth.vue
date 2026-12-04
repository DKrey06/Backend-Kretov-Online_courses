<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";

const API_URL = "http://localhost:8000";
const router = useRouter();

const isLogin = ref(true);
const username = ref("");
const password = ref("");
const message = ref({ text: "", type: "" });

const submit = async () => {
  message.value = { text: "", type: "" };
  const endpoint = isLogin.value ? "/auth/login" : "/auth/register";

  try {
    const res = await fetch(`${API_URL}${endpoint}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        username: username.value,
        password: password.value,
      }),
    });

    if (res.status === 401) throw new Error("Неверный логин или пароль");
    if (res.status === 429)
      throw new Error("Слишком много попыток. Подождите минуту.");
    if (res.status === 409)
      throw new Error("Пользователь с таким логином уже существует");
    if (res.status === 400)
      throw new Error(
        "Данные введены неверно (логин от 3 символов, пароль от 4)",
      );
    if (!res.ok) throw new Error("Ошибка авторизации");

    const data = await res.json();

    if (isLogin.value) {
      localStorage.setItem("token", data.access_token);
      localStorage.setItem("username", username.value);
      router.push("/courses");
    } else {
      message.value = {
        text: "Успешно зарегистрирован! Теперь войдите.",
        type: "success",
      };
      isLogin.value = true;
      password.value = "";
    }
  } catch (e) {
    message.value = { text: e.message, type: "error" };
  }
};

const toggleMode = () => {
  isLogin.value = !isLogin.value;
  message.value = { text: "", type: "" };
};
</script>

<template>
  <div class="auth-wrapper">
    <div class="auth-card">
      <img
        :src="isLogin ? '/Cat.jpg' : '/Cat_reg.jpg'"
        alt="Котик"
        class="auth-cat"
      />

      <h2 class="auth-title">
        {{ isLogin ? "Вход в систему" : "Регистрация" }}
      </h2>

      <div v-if="message.text" :class="['message', message.type]">
        {{ message.text }}
      </div>

      <div class="form-group">
        <label>Логин:</label>
        <input v-model="username" placeholder="От 3 символов" />
      </div>

      <div class="form-group">
        <label>Пароль:</label>
        <input v-model="password" type="password" placeholder="От 4 символов" />
      </div>

      <button @click="submit" class="btn-primary">
        {{ isLogin ? "Войти" : "Зарегистрироваться" }}
      </button>

      <p class="toggle-text">
        {{ isLogin ? "Нет аккаунта?" : "Уже есть аккаунт?" }}
        <a href="#" @click.prevent="toggleMode">{{
          isLogin ? "Зарегистрироваться" : "Войти"
        }}</a>
      </p>
    </div>
  </div>
</template>

<style scoped>
.auth-wrapper {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
  padding: 20px;
  background-color: #9c6584;
}

.auth-card {
  background-color: var(--card-bg);
  border: 1px solid var(--border);
  padding: 40px;
  border-radius: 12px;
  width: 100%;
  max-width: 420px;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3);
}

.auth-cat {
  display: block;
  width: 120px;
  height: 120px;
  object-fit: cover;
  border-radius: 50%;
  margin: 0 auto 20px auto;
  border: 3px solid #9c6584;
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
}

.auth-title {
  text-align: center;
  margin-bottom: 30px;
  font-size: 24px;
  color: #ffffff;
}

.form-group {
  margin-bottom: 20px;
}

label {
  display: block;
  margin-bottom: 8px;
  color: var(--text-muted);
  font-size: 14px;
  font-weight: 500;
}

.toggle-text {
  text-align: center;
  margin-top: 24px;
  font-size: 14px;
  color: var(--text-muted);
}

.toggle-text a {
  color: #ffffff;
  font-weight: 600;
  text-decoration: underline;
}

.toggle-text a:hover {
  color: var(--text-muted);
}
</style>
