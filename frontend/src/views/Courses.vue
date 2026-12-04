<script setup>
import { ref, onMounted } from "vue";
import { useRouter } from "vue-router";

const API_URL = "http://localhost:8000";
const router = useRouter();

const courses = ref([]);
const token = ref(localStorage.getItem("token"));
const username = ref(localStorage.getItem("username"));
const newCourse = ref({ title: "", teacher: "", seats: 10 });
const message = ref({ text: "", type: "" });

const loadCourses = async () => {
  try {
    const res = await fetch(`${API_URL}/api/courses`);
    if (!res.ok) throw new Error("Ошибка загрузки курсов");
    courses.value = await res.json();
  } catch (e) {
    showMessage(e.message, "error");
  }
};

const createCourse = async () => {
  message.value = { text: "", type: "" };
  try {
    const res = await fetch(`${API_URL}/api/courses`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token.value}`,
      },
      body: JSON.stringify(newCourse.value),
    });

    if (res.status === 401) throw new Error("Сессия истекла. Войдите снова.");
    if (res.status === 400)
      throw new Error(
        "Проверьте данные (пустые поля или неверное количество мест)",
      );
    if (!res.ok) throw new Error("Ошибка создания курса");

    showMessage("Курс создан!", "success");
    newCourse.value = { title: "", teacher: "", seats: 10 };
    loadCourses();
  } catch (e) {
    showMessage(e.message, "error");
  }
};

const deleteCourse = async (id) => {
  message.value = { text: "", type: "" };
  try {
    const res = await fetch(`${API_URL}/api/courses/${id}`, {
      method: "DELETE",
      headers: { Authorization: `Bearer ${token.value}` },
    });

    if (res.status === 401) throw new Error("Сессия истекла");
    if (res.status === 403) throw new Error("Вы не можете удалить чужой курс");
    if (res.status === 404) throw new Error("Курс уже удалён");
    if (!res.ok) throw new Error("Ошибка удаления");

    showMessage("Курс удалён", "success");
    loadCourses();
  } catch (e) {
    showMessage(e.message, "error");
  }
};

const logout = () => {
  localStorage.removeItem("token");
  localStorage.removeItem("username");
  router.push("/");
};

const showMessage = (text, type) => {
  message.value = { text, type };
};

onMounted(() => {
  if (!token.value) {
    router.push("/");
  } else {
    loadCourses();
  }
});
</script>

<template>
  <div class="container">
    <header class="header">
      <h1>Каталог курсов</h1>
      <div class="user-info">
        <span
          >Вы вошли как <strong>{{ username }}</strong></span
        >
        <button
          @click="logout"
          class="btn-outline"
          style="padding: 8px 16px; font-size: 14px"
        >
          Выйти
        </button>
      </div>
    </header>

    <div v-if="message.text" :class="['message', message.type]">
      {{ message.text }}
    </div>

    <div class="card create-section">
      <h3>Добавить новый курс</h3>
      <div class="form-row">
        <input
          v-model="newCourse.title"
          placeholder="Название курса"
          class="input-field"
        />
        <input
          v-model="newCourse.teacher"
          placeholder="Преподаватель"
          class="input-field"
        />
        <input
          v-model.number="newCourse.seats"
          type="number"
          placeholder="Мест"
          class="input-field seats-input"
        />
        <button @click="createCourse" class="btn-primary" style="width: auto">
          Создать
        </button>
      </div>
    </div>

    <div class="course-list">
      <div v-for="course in courses" :key="course.id" class="course-item">
        <div class="course-info">
          <div class="course-title">{{ course.title }}</div>
          <div class="course-meta">
            Преподаватель: {{ course.teacher }} <br />
            Свободных мест: {{ course.seats }}
          </div>
        </div>
        <button @click="deleteCourse(course.id)" class="btn-danger">
          Удалить
        </button>
      </div>
      <div v-if="courses.length === 0" class="empty-state">
        Курсов пока нет. Создайте первый!
      </div>
    </div>

    <img src="/Cat_main.jpg" alt="Котик" class="fixed-cat" />
  </div>
</template>

<style scoped>
.container {
  max-width: 900px;
  margin: 0 auto;
  padding: 40px 20px;
}

.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 30px;
  padding-bottom: 20px;
  border-bottom: 1px solid var(--border);
}

.user-info {
  display: flex;
  align-items: center;
  gap: 20px;
  color: var(--text-muted);
}

.form-row {
  display: flex;
  gap: 15px;
  align-items: flex-start;
}

.input-field {
  margin-bottom: 0;
}

.seats-input {
  width: 100px;
  flex-shrink: 0;
}

.course-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.course-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background-color: var(--card-bg);
  border: 1px solid var(--border);
  padding: 20px;
  border-radius: 8px;
  transition: border-color 0.2s;
}

.course-item:hover {
  border-color: var(--primary);
}

.course-title {
  font-size: 18px;
  font-weight: 600;
  color: #fff;
  margin-bottom: 6px;
}

.course-meta {
  color: var(--text-muted);
  font-size: 14px;
  line-height: 1.5;
}

.empty-state {
  text-align: center;
  padding: 40px;
  color: var(--text-muted);
  font-style: italic;
}

.fixed-cat {
  position: fixed;
  bottom: 20px;
  left: 20px;
  width: 120px;
  height: 120px;
  object-fit: cover;
  border-radius: 8px;
  border: 3px solid var(--border);
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.4);
  z-index: 100;
}
</style>
