<script setup>
import { ref, onMounted } from "vue";
import { useRoute, useRouter } from "vue-router";

const API_URL = "http://localhost:8000";
const route = useRoute();
const router = useRouter();

const courseId = route.params.id;
const course = ref(null);
const enrollments = ref([]);
const newEnrollment = ref({
  student: "",
  email: "",
  enrolled_at: new Date().toISOString().split("T")[0],
});
const message = ref({ text: "", type: "" });

const getCsrfToken = () => {
  const match = document.cookie.match(new RegExp("(^| )csrf_token=([^;]+)"));
  return match ? match[2] : "";
};

const loadData = async () => {
  try {
    const courseRes = await fetch(`${API_URL}/api/courses/${courseId}`);
    if (courseRes.status === 404) throw new Error("Курс не найден");
    if (!courseRes.ok) throw new Error("Ошибка загрузки курса");
    course.value = await courseRes.json();

    const enrRes = await fetch(
      `${API_URL}/api/courses/${courseId}/enrollments`,
    );
    if (!enrRes.ok) throw new Error("Ошибка загрузки записей");
    enrollments.value = await enrRes.json();
  } catch (e) {
    showMessage(e.message, "error");
  }
};

const addEnrollment = async () => {
  message.value = { text: "", type: "" };
  try {
    const res = await fetch(`${API_URL}/api/courses/${courseId}/enrollments`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRF-Token": getCsrfToken(),
      },
      credentials: "include",
      body: JSON.stringify(newEnrollment.value),
    });

    if (res.status === 401) throw new Error("Нужно войти в систему");
    if (res.status === 409)
      throw new Error("На курс больше нет свободных мест");
    if (res.status === 400)
      throw new Error("Проверьте заполнение полей (email, дата)");
    if (!res.ok) throw new Error("Ошибка записи");

    showMessage("Вы успешно записаны на курс!", "success");
    newEnrollment.value = {
      student: "",
      email: "",
      enrolled_at: new Date().toISOString().split("T")[0],
    };
    loadData();
  } catch (e) {
    showMessage(e.message, "error");
  }
};

const showMessage = (text, type) => {
  message.value = { text, type };
};

const goBack = () => router.push("/courses");

onMounted(loadData);
</script>

<template>
  <div class="container">
    <button @click="goBack" class="btn-outline" style="margin-bottom: 20px">
      ← Назад к курсам
    </button>

    <div v-if="message.text" :class="['message', message.type]">
      {{ message.text }}
    </div>

    <div v-if="course" class="card">
      <h2>{{ course.title }}</h2>
      <p style="color: var(--text-muted); margin: 5px 0">
        Преподаватель: {{ course.teacher }}
      </p>
      <p style="color: var(--text-muted); margin: 5px 0">
        Всего мест: {{ course.seats }}
      </p>
    </div>

    <div class="card">
      <h3>Записаться на курс</h3>
      <div class="form-row">
        <input
          v-model="newEnrollment.student"
          placeholder="Имя студента"
          class="input-field"
        />
        <input
          v-model="newEnrollment.email"
          type="email"
          placeholder="Email"
          class="input-field"
        />
        <input
          v-model="newEnrollment.enrolled_at"
          type="date"
          class="input-field"
          style="width: 150px"
        />
        <button @click="addEnrollment" class="btn-primary" style="width: auto">
          Записаться
        </button>
      </div>
    </div>

    <h3>Список записавшихся ({{ enrollments.length }})</h3>
    <div class="course-list">
      <div v-for="enr in enrollments" :key="enr.id" class="course-item">
        <div class="course-info">
          <div class="course-title">{{ enr.student }}</div>
          <div class="course-meta">
            Email: {{ enr.email }} <br />
            Дата записи: {{ enr.enrolled_at }}
          </div>
        </div>
      </div>
      <div v-if="enrollments.length === 0" class="empty-state">
        На этот курс пока никто не записался.
      </div>
    </div>
  </div>
</template>
