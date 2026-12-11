<script setup>
import { ref, onMounted } from "vue";
import { useRouter } from "vue-router";

const API_URL = "http://localhost:8000";
const router = useRouter();

const courses = ref([]);
const username = ref(localStorage.getItem("username"));
const newCourse = ref({ title: "", teacher: "", seats: 10 });
const message = ref({ text: "", type: "" });

const editingId = ref(null);
const editForm = ref({ title: "", teacher: "", seats: 0 });

const getCsrfToken = () => {
  const match = document.cookie.match(new RegExp("(^| )csrf_token=([^;]+)"));
  return match ? match[2] : "";
};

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
        "X-CSRF-Token": getCsrfToken(),
      },
      credentials: "include",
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

const startEdit = (course) => {
  editingId.value = course.id;
  editForm.value = {
    title: course.title,
    teacher: course.teacher,
    seats: course.seats,
  };
};

const cancelEdit = () => {
  editingId.value = null;
};

const saveEdit = async (id) => {
  message.value = { text: "", type: "" };
  try {
    const res = await fetch(`${API_URL}/api/courses/${id}`, {
      method: "PATCH",
      headers: {
        "Content-Type": "application/json",
        "X-CSRF-Token": getCsrfToken(),
      },
      credentials: "include",
      body: JSON.stringify(editForm.value),
    });

    if (res.status === 401) throw new Error("Сессия истекла");
    if (res.status === 403) throw new Error("Вы не можете изменить чужой курс");
    if (res.status === 400) throw new Error("Неверные данные");
    if (!res.ok) throw new Error("Ошибка редактирования");

    showMessage("Курс обновлён!", "success");
    editingId.value = null;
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
      headers: {
        "X-CSRF-Token": getCsrfToken(),
      },
      credentials: "include",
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

const logout = async () => {
  await fetch(`${API_URL}/auth/logout`, {
    method: "POST",
    credentials: "include",
  });
  localStorage.removeItem("username");
  router.push("/");
};

const showMessage = (text, type) => {
  message.value = { text, type };
};

onMounted(async () => {
  try {
    const res = await fetch(`${API_URL}/auth/me`, { credentials: "include" });
    if (res.status === 401) {
      router.push("/");
    } else {
      loadCourses();
    }
  } catch {
    router.push("/");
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
        <div
          v-if="editingId === course.id"
          class="edit-form"
          style="width: 100%; display: flex; flex-direction: column; gap: 10px"
        >
          <input
            v-model="editForm.title"
            class="input-field"
            style="margin-bottom: 0"
          />
          <input
            v-model="editForm.teacher"
            class="input-field"
            style="margin-bottom: 0"
          />
          <input
            v-model.number="editForm.seats"
            type="number"
            class="input-field"
            style="margin-bottom: 0"
          />
          <div style="display: flex; gap: 10px; margin-top: 5px">
            <button @click="saveEdit(course.id)" class="btn-primary">
              Сохранить
            </button>
            <button @click="cancelEdit" class="btn-outline">Отмена</button>
          </div>
        </div>

        <template v-else>
          <div
            class="course-info"
            @click="router.push(`/courses/${course.id}`)"
            style="cursor: pointer"
          >
            <div class="course-title">{{ course.title }}</div>
            <div class="course-meta">
              Преподаватель: {{ course.teacher }} <br />
              Свободных мест: {{ course.seats }}
            </div>
          </div>
          <div style="display: flex; gap: 10px">
            <button @click="startEdit(course)" class="btn-outline">
              Редактировать
            </button>
            <button @click="deleteCourse(course.id)" class="btn-danger">
              Удалить
            </button>
          </div>
        </template>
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
  flex-wrap: wrap;
  gap: 15px;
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
