import { createApp } from "vue";
import { createRouter, createWebHistory } from "vue-router";
import App from "./App.vue";
import Auth from "./views/Auth.vue";
import Courses from "./views/Courses.vue";
import CourseDetail from "./views/CourseDetail.vue";
import "./style.css";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", component: Auth },
    { path: "/courses", component: Courses },
    { path: "/courses/:id", component: CourseDetail },
  ],
});

const app = createApp(App);
app.use(router);
app.mount("#app");
