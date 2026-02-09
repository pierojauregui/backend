-- phpMyAdmin SQL Dump
-- version 5.2.1deb3
-- https://www.phpmyadmin.net/
--
-- Servidor: localhost:3306
-- Tiempo de generación: 09-02-2026 a las 15:40:16
-- Versión del servidor: 8.0.45-0ubuntu0.24.04.1
-- Versión de PHP: 8.3.6

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Base de datos: `plataforma_cursos`
--

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `anuncios_trabajo`
--

CREATE TABLE `anuncios_trabajo` (
  `id` int NOT NULL,
  `posicion` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `descripcion` text COLLATE utf8mb4_unicode_ci NOT NULL,
  `requisitos` text COLLATE utf8mb4_unicode_ci NOT NULL,
  `remuneracion` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `imagen_url` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `activo` tinyint(1) DEFAULT '1',
  `fecha_creacion` datetime DEFAULT CURRENT_TIMESTAMP,
  `fecha_actualizacion` datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `asignaciones_profesor_curso`
--

CREATE TABLE `asignaciones_profesor_curso` (
  `id` int NOT NULL,
  `id_profesor` int NOT NULL,
  `id_curso` int NOT NULL,
  `fecha_asignacion` date DEFAULT (curdate()),
  `fecha_inicio` date DEFAULT NULL,
  `fecha_fin` date DEFAULT NULL,
  `estado` enum('activo','inactivo','finalizado') COLLATE utf8mb4_general_ci DEFAULT 'activo',
  `observaciones` text COLLATE utf8mb4_general_ci,
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `asignaciones_profesor_curso`
--

INSERT INTO `asignaciones_profesor_curso` (`id`, `id_profesor`, `id_curso`, `fecha_asignacion`, `fecha_inicio`, `fecha_fin`, `estado`, `observaciones`, `created_at`, `updated_at`) VALUES
(10, 16, 28, '2026-01-20', NULL, NULL, 'activo', NULL, '2026-01-20 14:25:52', '2026-01-20 14:25:52'),
(11, 18, 22, '2026-01-20', NULL, NULL, 'activo', NULL, '2026-01-20 15:42:40', '2026-01-20 15:42:40');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `asistencias`
--

CREATE TABLE `asistencias` (
  `id` int NOT NULL,
  `id_clase` int NOT NULL,
  `id_alumno` int NOT NULL,
  `id_horario_clase` int DEFAULT NULL,
  `fecha_clase` date NOT NULL,
  `hora_entrada` time DEFAULT NULL,
  `hora_salida` time DEFAULT NULL,
  `estado_asistencia` enum('presente','ausente','tardanza','justificado') COLLATE utf8mb4_general_ci NOT NULL,
  `observaciones` text COLLATE utf8mb4_general_ci,
  `ip_conexion` varchar(45) COLLATE utf8mb4_general_ci DEFAULT NULL,
  `dispositivo` varchar(100) COLLATE utf8mb4_general_ci DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `banners`
--

CREATE TABLE `banners` (
  `id` int NOT NULL,
  `imagen_web` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `imagen_tablet` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `imagen_mobile` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `gradiente` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
  `activo` tinyint(1) DEFAULT '1',
  `orden` int DEFAULT '1',
  `fecha_creacion` datetime DEFAULT CURRENT_TIMESTAMP,
  `fecha_modificacion` datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Volcado de datos para la tabla `banners`
--

INSERT INTO `banners` (`id`, `imagen_web`, `imagen_tablet`, `imagen_mobile`, `gradiente`, `activo`, `orden`, `fecha_creacion`, `fecha_modificacion`) VALUES
(1, 'web_bb0641feb241.png', 'tablet_3cdd8936093e.png', 'mobile_1031308becdd.png', 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)', 1, 1, '2026-01-20 16:10:46', '2026-01-20 16:10:45'),
(2, 'web_49d4141af4a3.png', NULL, NULL, 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)', 1, 2, '2026-01-28 03:35:23', '2026-01-28 03:35:22');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `bloques_horario`
--

CREATE TABLE `bloques_horario` (
  `id` int NOT NULL,
  `nombre` varchar(50) COLLATE utf8mb4_general_ci NOT NULL,
  `hora_inicio` time NOT NULL,
  `hora_fin` time NOT NULL,
  `activo` tinyint DEFAULT '1'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `bloques_horario`
--

INSERT INTO `bloques_horario` (`id`, `nombre`, `hora_inicio`, `hora_fin`, `activo`) VALUES
(1, '07:00 - 08:30', '07:00:00', '08:30:00', 1),
(2, '08:30 - 10:00', '08:30:00', '10:00:00', 1),
(3, '10:00 - 11:30', '10:00:00', '11:30:00', 1),
(4, '11:30 - 13:00', '11:30:00', '13:00:00', 1),
(5, '13:00 - 14:30', '13:00:00', '14:30:00', 1),
(6, '14:30 - 16:00', '14:30:00', '16:00:00', 1),
(7, '16:00 - 17:30', '16:00:00', '17:30:00', 1),
(8, '17:30 - 19:00', '17:30:00', '19:00:00', 1),
(9, '19:00 - 20:30', '19:00:00', '20:30:00', 1),
(10, '20:30 - 22:00', '20:30:00', '22:00:00', 1);

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `calificaciones_examen`
--

CREATE TABLE `calificaciones_examen` (
  `id` int NOT NULL,
  `id_examen` int NOT NULL,
  `id_alumno` int NOT NULL,
  `intento_numero` int DEFAULT '1',
  `nota_obtenida` decimal(5,2) NOT NULL,
  `puntos_totales` decimal(5,2) NOT NULL,
  `puntos_obtenidos` decimal(5,2) NOT NULL,
  `porcentaje` decimal(5,2) NOT NULL,
  `aprobado` tinyint(1) DEFAULT '0',
  `fecha_inicio` datetime NOT NULL,
  `fecha_fin` datetime DEFAULT NULL,
  `tiempo_total_minutos` int DEFAULT NULL,
  `observaciones` text COLLATE utf8mb4_general_ci,
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `categorias`
--

CREATE TABLE `categorias` (
  `id` int NOT NULL,
  `descripcion` varchar(100) COLLATE utf8mb4_general_ci DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `categorias`
--

INSERT INTO `categorias` (`id`, `descripcion`) VALUES
(8, 'EDUCACIÓN'),
(9, 'NOMBRAMIENTO'),
(10, 'ASCENSO'),
(11, 'INICIAL'),
(12, 'PRIMARIA'),
(13, 'SECUNDARIA');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `clases`
--

CREATE TABLE `clases` (
  `id` int NOT NULL,
  `id_modulo` int NOT NULL,
  `id_asignacion` int DEFAULT NULL,
  `numero_clase` int NOT NULL,
  `titulo` varchar(200) COLLATE utf8mb4_general_ci NOT NULL,
  `descripcion` text COLLATE utf8mb4_general_ci,
  `contenido_html` text COLLATE utf8mb4_general_ci,
  `url_video` varchar(500) COLLATE utf8mb4_general_ci DEFAULT NULL,
  `duracion_minutos` int DEFAULT NULL,
  `orden` int NOT NULL,
  `fecha_clase` date DEFAULT NULL,
  `hora_inicio` time DEFAULT NULL,
  `hora_fin` time DEFAULT NULL,
  `tipo_clase` enum('teorica','practica','evaluacion','taller') COLLATE utf8mb4_general_ci DEFAULT 'teorica',
  `estado` enum('programada','en_vivo','finalizada','cancelada') COLLATE utf8mb4_general_ci DEFAULT 'programada',
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `clases`
--

INSERT INTO `clases` (`id`, `id_modulo`, `id_asignacion`, `numero_clase`, `titulo`, `descripcion`, `contenido_html`, `url_video`, `duracion_minutos`, `orden`, `fecha_clase`, `hora_inicio`, `hora_fin`, `tipo_clase`, `estado`, `created_at`, `updated_at`) VALUES
(11, 18, 10, 1, 'Sesión 01 ', '', NULL, NULL, 120, 1, NULL, NULL, NULL, 'teorica', 'programada', '2026-01-20 21:38:11', '2026-01-20 21:38:11'),
(12, 18, 10, 2, 'SESIÒN 02', '', NULL, NULL, 90, 2, NULL, NULL, NULL, 'teorica', 'programada', '2026-01-20 21:51:26', '2026-01-20 21:51:26'),
(13, 18, 10, 3, 'SESIÒN 03', '', NULL, NULL, 120, 3, NULL, NULL, NULL, 'teorica', 'programada', '2026-01-20 21:51:55', '2026-01-20 21:51:55'),
(14, 21, 11, 1, 'Sesion 01', '', NULL, NULL, 90, 1, NULL, NULL, NULL, 'teorica', 'programada', '2026-01-28 02:58:20', '2026-01-28 02:58:20');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `clases_vistas`
--

CREATE TABLE `clases_vistas` (
  `id` int NOT NULL,
  `id_clase` int NOT NULL,
  `id_alumno` int NOT NULL,
  `fecha_vista` datetime DEFAULT CURRENT_TIMESTAMP,
  `tiempo_visto` int DEFAULT '0',
  `completada` tinyint(1) DEFAULT '0',
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `cursos`
--

CREATE TABLE `cursos` (
  `id` int NOT NULL,
  `nombre` varchar(100) COLLATE utf8mb4_general_ci NOT NULL,
  `descripcion` varchar(200) COLLATE utf8mb4_general_ci NOT NULL,
  `precio_real` decimal(10,2) NOT NULL,
  `precio_oferta` decimal(10,2) DEFAULT NULL,
  `contenido` text COLLATE utf8mb4_general_ci,
  `categoria_id` int NOT NULL,
  `modalidad` enum('asincrono','sincrono') COLLATE utf8mb4_general_ci DEFAULT 'asincrono',
  `requisitos` varchar(200) COLLATE utf8mb4_general_ci DEFAULT NULL,
  `duracion_horas` int DEFAULT NULL,
  `publicado` tinyint(1) DEFAULT '0',
  `imagen_url` varchar(255) COLLATE utf8mb4_general_ci DEFAULT NULL,
  `video_url` varchar(255) COLLATE utf8mb4_general_ci DEFAULT NULL,
  `numero_modulos` int DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `cursos`
--

INSERT INTO `cursos` (`id`, `nombre`, `descripcion`, `precio_real`, `precio_oferta`, `contenido`, `categoria_id`, `modalidad`, `requisitos`, `duracion_horas`, `publicado`, `imagen_url`, `video_url`, `numero_modulos`) VALUES
(22, 'PROGRAMA DE NOMBRAMIENTO DOCENTE 2026-NIVEL INICIAL', 'Programa de capacitación intensiva dirigido a docentes de Educación Inicial.', 150.00, 100.00, 'MÓDULO 01. Desarrollo y Aprendizaje Infantil. \r\nMÓDULO 02. Práctica Pedagógica y Didáctica.\r\nMÓDULO 03. Gestión del Aula y Clima. \r\nMÓDULO 04. Evaluación Formativa en Inicial \r\nMÓDULO 05. Entrenamiento para el Examen de Nombramiento', 9, 'asincrono', 'Docentes titulados o egresados de Educación Inicial.\r\nConocimiento básico del Currículo Nacional de la Educación Básica.\r\nInterés en el ingreso a la Carrera Pública Magisterial.\r\n', 20, 1, '/uploads/banners/b25d89d9-ec70-4a2a-b795-d36ae22d9618.png', NULL, 5),
(23, 'PROGRAMA DE NOMBRAMIENTO DOCENTE 2026-NIVEL PRIMARIA ', 'Programa de capacitación intensiva dirigido a docentes de Educación Primaria.', 150.00, 100.00, 'MÓDULO 01. Habilidades Generales.\r\nMÓDULO 02. Conocimientos Pedagógicos y Curriculares.\r\nMÓDULO 03. Didáctica Específica-Didáctica de las áreas y competencias propias del nivel Primaria.\r\nMÓDULO 04. Gestión del Aula y Tutoría.\r\nMÓDULO 05. Conocimientos Específicos.\r\nMÓDULO 06 Y 07. Estrategias y Normativa\r\nMÓDULO 08. Cierre y Práctica-Simulacros diferenciado y elaboración de un portafolio de evidencias pedagógicas.', 9, 'asincrono', 'Docentes titulados o egresados de Educación Primaria.\r\nConocimiento básico del Currículo Nacional de la Educación Básica.\r\nInterés en el ingreso a la Carrera Pública Magisterial.\r\n', 20, 1, '/uploads/banners/45c53321-47e7-439a-9259-a39b3a93c171.png', NULL, 8),
(24, 'PROGRAMA DE NOMBRAMIENTO DOCENTE 2026-NIVEL SECUNDARIA ', 'Programa de capacitación intensiva dirigido a docentes de Educación Secundaria.', 150.00, 100.00, 'MÓDULO 01: Habilidades Generales.\r\nMÓDULO 02: Conocimientos Pedagógicos y Curriculares.\r\nMÓDULO 03: Didáctica por Nivel Educativo. \r\nMÓDULO 04: Gestión del Aula y Tutoría. \r\nMÓDULO 05: Conocimientos Específicos por Nivel y Especialidad.\r\nMÓDULO 06: Estrategias de Resolución del Examen.\r\nMÓDULO 07: Normativa Educativa Vigente.\r\nMÓDULO 08: Simulacros y Proyecto Integrador Final.\r\n', 9, 'asincrono', 'Docentes titulados o egresados de Educación Secundaria.\r\nConocimiento básico del Currículo Nacional de la Educación Básica.\r\nInterés en el ingreso a la Carrera Pública Magisterial.', 19, 1, '/uploads/banners/952c7b3f-b7ce-4f6c-b401-0fffc4effddb.png', NULL, 8),
(25, 'PROGRAMA DE ASCENSO DE ESCALA 2026 - NIVEL INICIAL', 'Este programa está diseñado bajo un enfoque de casuística pedagógica, para que enfrentes el examen con total seguridad.', 250.00, 200.00, 'Módulo 1: Fundamentos del desarrollo infantil.\r\nMódulo 2: Enfoque del nivel.\r\nMódulo 3: Didáctica de las áreas.\r\nMódulo 4: Planificación y evaluación formativa en el ciclo I y II.\r\n', 10, 'asincrono', 'Permanencia.\r\nIdoneidad Ética: No contar con sanciones vigentes.\r\nSituación Laboral: Ser docente nombrado y encontrarse en servicio activo al momento de la inscripción.\r\n', 120, 1, '/uploads/banners/a0ae2224-e532-4a65-a154-11a166c5d41e.png', NULL, 4),
(26, 'PROGRAMA DE ASCENSO DE ESCALA 2026 - NIVEL IPRIMARIA', 'Este programa está diseñado bajo un enfoque de casuística pedagógica, para que enfrentes el examen con total seguridad.', 250.00, 200.00, 'Módulo 1: Características del estudiante de primaria y teorías del aprendizaje.\r\nMódulo 2: Didáctica de la Comunicación.\r\nMódulo 3: Didáctica de Ciencia y Tecnología, y Personal Social.\r\nMódulo 4: Estrategias de retroalimentación y herramientas TIC para el aula.\r\n', 10, 'asincrono', '\r\nPermanencia. \r\nIdoneidad Ética.\r\nSituación Laboral: Ser docente nombrado y encontrarse en servicio activo al momento de la inscripción.\r\n', 120, 1, '/uploads/banners/bc873c6c-0241-4391-bd71-d67067768536.png', NULL, 4),
(27, 'PROGRAMA DE ASCENSO DE ESCALA 2026 - NIVEL SECUNDARIA', 'Nuestro programa está diseñado bajo un enfoque de casuística pedagógica, para que enfrentes el examen con total seguridad.', 250.00, 200.00, 'Módulo 1: Desarrollo del adolescente y tutoría.\r\nMódulo 2: Conocimientos pedagógicos generales: Principios de la educación peruana y enfoques transversales.\r\nMódulo 3: Especialidad.\r\nMódulo 4: Análisis de evidencias de aprendizaje y criterios de evaluación según estándares.\r\n', 10, 'asincrono', 'Permanencia.\r\nIdoneidad Ética.\r\nSituación Laboral: Ser docente nombrado y encontrarse en servicio activo al momento de la inscripción.\r\n', 18, 1, '/uploads/banners/25f59ffd-7c09-4e37-84d1-ce8f70f79d47.png', NULL, 4),
(28, 'INTELIGENCIA ARTIFICIAL APLICADA A LA EDUCACIÓN ', 'El programa busca fortalecer las competencias digitales de los docentes para integrar herramientas de IA Generativa en la práctica pedagógica.', 200.00, 149.99, 'El programa se divide generalmente en 4 módulos estratégicos:\r\nMÓDULO 01: Fundamentos de la IA y Ética Docente.\r\nMÓDULO 02: IA para la Planificación Curricular. \r\nMÓDULO 03: Herramientas de IA Generativa.\r\nMÓDULO 04: Evaluación Formativa con IA. ', 8, 'asincrono', 'Ser docente de educación básica.\r\nEquipamiento: Contar con un dispositivo (laptop o tablet) y conexión estable a internet.\r\n', 384, 1, '/uploads/banners/ea98a877-376c-4820-991e-0194572f6e88.png', NULL, 3);

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `dias_semana`
--

CREATE TABLE `dias_semana` (
  `id` int NOT NULL,
  `nombre` varchar(20) COLLATE utf8mb4_general_ci NOT NULL,
  `activo` tinyint DEFAULT '1'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `dias_semana`
--

INSERT INTO `dias_semana` (`id`, `nombre`, `activo`) VALUES
(1, 'Lunes', 1),
(2, 'Martes', 1),
(3, 'Miércoles', 1),
(4, 'Jueves', 1),
(5, 'Viernes', 1),
(6, 'Sábado', 1),
(7, 'Domingo', 1);

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `examenes`
--

CREATE TABLE `examenes` (
  `id` int NOT NULL,
  `id_curso` int NOT NULL,
  `id_modulo` int DEFAULT NULL,
  `id_profesor` int NOT NULL,
  `id_asignacion` int DEFAULT NULL,
  `titulo` varchar(200) COLLATE utf8mb4_general_ci NOT NULL,
  `descripcion` text COLLATE utf8mb4_general_ci,
  `tipo_examen` enum('parcial','final','practica','quiz') COLLATE utf8mb4_general_ci NOT NULL,
  `fecha_inicio` datetime NOT NULL,
  `fecha_fin` datetime NOT NULL,
  `duracion_minutos` int NOT NULL,
  `intentos_permitidos` int DEFAULT '1',
  `nota_minima_aprobacion` decimal(5,2) DEFAULT '11.00',
  `mostrar_respuestas` tinyint(1) DEFAULT '0',
  `aleatorizar_preguntas` tinyint(1) DEFAULT '1',
  `estado` enum('borrador','publicado','cerrado') COLLATE utf8mb4_general_ci DEFAULT 'borrador',
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `foros`
--

CREATE TABLE `foros` (
  `id` int NOT NULL,
  `id_curso` int NOT NULL,
  `id_modulo` int DEFAULT NULL,
  `id_clase` int DEFAULT NULL,
  `id_creador` int NOT NULL,
  `id_asignacion` int DEFAULT NULL,
  `titulo` varchar(200) COLLATE utf8mb4_general_ci NOT NULL,
  `descripcion` text COLLATE utf8mb4_general_ci,
  `tipo_foro` enum('general','dudas','tareas','debate','anuncios') COLLATE utf8mb4_general_ci DEFAULT 'general',
  `esta_fijado` tinyint(1) DEFAULT '0',
  `permite_respuestas` tinyint(1) DEFAULT '1',
  `estado` enum('abierto','cerrado','archivado') COLLATE utf8mb4_general_ci DEFAULT 'abierto',
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `foros`
--

INSERT INTO `foros` (`id`, `id_curso`, `id_modulo`, `id_clase`, `id_creador`, `id_asignacion`, `titulo`, `descripcion`, `tipo_foro`, `esta_fijado`, `permite_respuestas`, `estado`, `created_at`, `updated_at`) VALUES
(5, 22, NULL, NULL, 18, 11, 'DUDAS MODULO 01', 'HOLA ESTUDIANTES A TRAVES DE ESTE FORO ESTA DANDO RESPUESTA A SUS INQUIETUDES', 'general', 0, 1, 'abierto', '2026-01-20 17:48:02', '2026-01-20 17:48:02');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `horarios_clase`
--

CREATE TABLE `horarios_clase` (
  `id` int NOT NULL,
  `id_asignacion` int NOT NULL,
  `dia_semana` enum('Lunes','Martes','Miércoles','Jueves','Viernes','Sábado','Domingo') CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  `hora_inicio` time NOT NULL,
  `hora_fin` time NOT NULL,
  `aula` varchar(50) COLLATE utf8mb4_general_ci DEFAULT NULL,
  `modalidad` enum('presencial','virtual','hibrida') COLLATE utf8mb4_general_ci DEFAULT 'virtual',
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `horarios_clase`
--

INSERT INTO `horarios_clase` (`id`, `id_asignacion`, `dia_semana`, `hora_inicio`, `hora_fin`, `aula`, `modalidad`, `created_at`) VALUES
(16, 10, 'Lunes', '18:00:00', '20:00:00', NULL, 'virtual', '2026-01-20 14:25:52'),
(17, 11, 'Sábado', '16:00:00', '18:00:00', NULL, 'virtual', '2026-01-20 15:42:40');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `inscripciones_curso`
--

CREATE TABLE `inscripciones_curso` (
  `id` int NOT NULL,
  `id_alumno` int NOT NULL,
  `id_curso` int NOT NULL,
  `id_asignacion` int DEFAULT NULL,
  `fecha_inscripcion` date DEFAULT (curdate()),
  `estado` enum('activo','inactivo','completado','abandonado') COLLATE utf8mb4_general_ci DEFAULT 'activo',
  `progreso_porcentaje` decimal(5,2) DEFAULT '0.00',
  `fecha_inicio` date DEFAULT NULL,
  `fecha_fin_estimada` date DEFAULT NULL,
  `fecha_completado` date DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `observaciones` text COLLATE utf8mb4_general_ci,
  `monto_total_pagado` decimal(10,2) DEFAULT '0.00',
  `estado_pago_general` enum('sin_pagar','pago_parcial','pagado','devuelto') COLLATE utf8mb4_general_ci DEFAULT 'sin_pagar',
  `ultimo_metodo_pago` varchar(50) COLLATE utf8mb4_general_ci DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `inscripciones_curso`
--

INSERT INTO `inscripciones_curso` (`id`, `id_alumno`, `id_curso`, `id_asignacion`, `fecha_inscripcion`, `estado`, `progreso_porcentaje`, `fecha_inicio`, `fecha_fin_estimada`, `fecha_completado`, `created_at`, `updated_at`, `observaciones`, `monto_total_pagado`, `estado_pago_general`, `ultimo_metodo_pago`) VALUES
(5, 17, 28, 10, '2026-01-20', 'activo', 0.00, NULL, NULL, NULL, '2026-01-20 14:53:01', '2026-01-20 14:53:01', NULL, 149.99, 'pagado', 'efectivo'),
(6, 19, 22, 11, '2026-01-20', 'activo', 0.00, NULL, NULL, NULL, '2026-01-20 16:45:49', '2026-01-20 16:45:49', NULL, 50.00, 'pago_parcial', 'efectivo'),
(7, 19, 28, 10, '2026-01-20', 'activo', 0.00, NULL, NULL, NULL, '2026-01-20 21:41:48', '2026-01-20 21:41:48', NULL, 149.99, 'pagado', 'efectivo');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `material_clase`
--

CREATE TABLE `material_clase` (
  `id` int NOT NULL,
  `id_clase` int NOT NULL,
  `tipo_material` enum('documento','presentacion','video','imagen','link','tarea') COLLATE utf8mb4_general_ci NOT NULL,
  `titulo` varchar(200) COLLATE utf8mb4_general_ci NOT NULL,
  `descripcion` text COLLATE utf8mb4_general_ci,
  `url_archivo` varchar(500) COLLATE utf8mb4_general_ci DEFAULT NULL,
  `url_externa` varchar(500) COLLATE utf8mb4_general_ci DEFAULT NULL,
  `tamano_archivo` bigint DEFAULT NULL,
  `formato_archivo` varchar(10) COLLATE utf8mb4_general_ci DEFAULT NULL,
  `es_descargable` tinyint(1) DEFAULT '1',
  `orden` int DEFAULT '0',
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `material_clase`
--

INSERT INTO `material_clase` (`id`, `id_clase`, `tipo_material`, `titulo`, `descripcion`, `url_archivo`, `url_externa`, `tamano_archivo`, `formato_archivo`, `es_descargable`, `orden`, `created_at`) VALUES
(24, 11, 'link', 'Introducción a la IA', NULL, NULL, 'https://drive.google.com/file/d/1BoFELs-wg9EpRycB9euLDGqmNlb4dZLp/view?usp=sharing', NULL, NULL, 1, 0, '2026-01-20 21:39:24'),
(25, 11, 'link', 'Video de la clase 01', NULL, NULL, 'https://drive.google.com/file/d/14Prb089lXKeLeA7Heg0RAp3k4I9mWy1u/view?usp=drive_link', NULL, NULL, 1, 0, '2026-01-20 21:40:39'),
(26, 12, 'link', 'DIAPOSITVAS SESION 02', NULL, NULL, 'https://drive.google.com/file/d/1WvhPZcxZtrnezcRBgJP6zEMAALr5h2sR/view?usp=sharing', NULL, NULL, 1, 0, '2026-01-20 21:53:25'),
(27, 13, 'link', 'DIAPO SESIÒN 03', NULL, NULL, 'https://drive.google.com/file/d/1jOLUBTa3viTY90ardlwgk32NAD1NIFsT/view?usp=sharing', NULL, NULL, 1, 0, '2026-01-20 21:54:01'),
(28, 12, 'link', 'VIDEO SESION 02', NULL, NULL, 'https://drive.google.com/file/d/1T2eYSn1AL4iFC4ZrzD_Ft3D79b6xf7TP/view?usp=drive_link', NULL, NULL, 1, 0, '2026-01-20 21:54:57'),
(29, 13, 'link', 'VIDEO SESION 03', NULL, NULL, 'https://drive.google.com/file/d/1Tzxpt7dAJje3487cDkf2dYqpFTCaj1ar/view?usp=drive_link', NULL, NULL, 1, 0, '2026-01-20 21:55:25'),
(30, 13, 'video', 'VIDEO PRUEBA', NULL, '/uploads/materiales/cc9092a1-0430-4964-9eb9-55e5bccb253c.mp4', NULL, 40315008, 'mp4', 1, 0, '2026-01-20 22:03:32');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `mensajes_foro`
--

CREATE TABLE `mensajes_foro` (
  `id` int NOT NULL,
  `id_foro` int NOT NULL,
  `id_usuario` int NOT NULL,
  `id_mensaje_padre` int DEFAULT NULL COMMENT 'Para respuestas a otros mensajes',
  `mensaje` text COLLATE utf8mb4_general_ci NOT NULL,
  `archivos_adjuntos` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `editado` tinyint(1) DEFAULT '0',
  `fecha_edicion` datetime DEFAULT NULL,
  `likes` int DEFAULT '0',
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP
) ;

--
-- Volcado de datos para la tabla `mensajes_foro`
--

INSERT INTO `mensajes_foro` (`id`, `id_foro`, `id_usuario`, `id_mensaje_padre`, `mensaje`, `archivos_adjuntos`, `editado`, `fecha_edicion`, `likes`, `created_at`) VALUES
(10, 5, 19, NULL, 'Hola mis tengo una dudad sobre los examenes', NULL, 0, NULL, 0, '2026-01-20 17:48:47'),
(11, 5, 18, NULL, 'Buen dia estudiante, que dudas tiene.', NULL, 0, NULL, 0, '2026-01-20 17:49:18');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `mensajes_personalizados`
--

CREATE TABLE `mensajes_personalizados` (
  `id` int NOT NULL,
  `titulo` varchar(255) COLLATE utf8mb4_general_ci NOT NULL,
  `contenido` text COLLATE utf8mb4_general_ci NOT NULL,
  `tipo_contenido` enum('texto','imagen','mixto') COLLATE utf8mb4_general_ci DEFAULT 'texto',
  `imagen_url` varchar(500) COLLATE utf8mb4_general_ci DEFAULT NULL,
  `dirigido_a` enum('todos','profesores','alumnos') COLLATE utf8mb4_general_ci DEFAULT 'todos',
  `activo` tinyint(1) DEFAULT '1',
  `mostrar_una_vez` tinyint(1) DEFAULT '0',
  `fecha_inicio` datetime DEFAULT NULL,
  `fecha_fin` datetime DEFAULT NULL,
  `created_by` int NOT NULL,
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `mensajes_personalizados`
--

INSERT INTO `mensajes_personalizados` (`id`, `titulo`, `contenido`, `tipo_contenido`, `imagen_url`, `dirigido_a`, `activo`, `mostrar_una_vez`, `fecha_inicio`, `fecha_fin`, `created_by`, `created_at`, `updated_at`) VALUES
(4, 'RECORDATORIO DE PAGO', 'Estimado Docente: Raul Rojas, esta pendiente la cuota Nº 06 por concepto de programa INTELIGENCIA ARTIFICIAL', 'texto', '', 'todos', 1, 0, '2026-01-29 00:00:00', '2026-01-31 00:00:00', 1, '2026-01-29 16:56:12', '2026-01-29 16:56:12');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `mensajes_vistos`
--

CREATE TABLE `mensajes_vistos` (
  `id` int NOT NULL,
  `mensaje_id` int NOT NULL,
  `usuario_id` int NOT NULL,
  `fecha_visto` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `modulos_curso`
--

CREATE TABLE `modulos_curso` (
  `id` int NOT NULL,
  `id_curso` int NOT NULL,
  `numero_modulo` int NOT NULL,
  `titulo` varchar(200) COLLATE utf8mb4_general_ci NOT NULL,
  `descripcion` text COLLATE utf8mb4_general_ci,
  `orden` int NOT NULL,
  `duracion_estimada` int DEFAULT NULL COMMENT 'En minutos',
  `estado` enum('activo','inactivo','borrador') COLLATE utf8mb4_general_ci DEFAULT 'activo',
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `modulos_curso`
--

INSERT INTO `modulos_curso` (`id`, `id_curso`, `numero_modulo`, `titulo`, `descripcion`, `orden`, `duracion_estimada`, `estado`, `created_at`, `updated_at`) VALUES
(18, 28, 1, 'INTRODUCCIÒN A LA IA', '', 1, NULL, 'activo', '2026-01-20 21:36:07', '2026-01-20 21:36:07'),
(19, 28, 2, 'LA INTELIGENCIA ARTIFICIAL', '', 2, NULL, 'activo', '2026-01-20 21:36:47', '2026-01-20 21:36:47'),
(21, 22, 1, 'PRINCIPIOS DE LA EDUCACIÓN PERUANA', 'En este modulo se abordara los principsios de la educacioòn peruana desde las bases elagles de politica educativa', 1, NULL, 'activo', '2026-01-28 02:53:38', '2026-01-29 03:26:47');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `noticias`
--

CREATE TABLE `noticias` (
  `id` int NOT NULL,
  `titulo` varchar(255) COLLATE utf8mb4_general_ci NOT NULL,
  `resumen` text COLLATE utf8mb4_general_ci,
  `contenido` longtext COLLATE utf8mb4_general_ci NOT NULL,
  `imagen_destacada` varchar(500) COLLATE utf8mb4_general_ci DEFAULT NULL,
  `categoria` enum('general','academico','eventos','sistema','importante') COLLATE utf8mb4_general_ci DEFAULT 'general',
  `dirigido_a` enum('todos','profesores','alumnos') COLLATE utf8mb4_general_ci DEFAULT 'todos',
  `publicado` tinyint(1) DEFAULT '0',
  `destacado` tinyint(1) DEFAULT '0',
  `fecha_publicacion` datetime DEFAULT NULL,
  `fecha_expiracion` datetime DEFAULT NULL,
  `vistas` int DEFAULT '0',
  `created_by` int NOT NULL,
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `pagos_inscripcion`
--

CREATE TABLE `pagos_inscripcion` (
  `id` int NOT NULL,
  `id_inscripcion` int NOT NULL,
  `numero_pago` int DEFAULT '1' COMMENT 'Para pagos en cuotas',
  `metodo_pago` enum('efectivo','tarjeta','transferencia','yape','plin','otro','tarjeta_culqi','yape_culqi') COLLATE utf8mb4_general_ci NOT NULL,
  `monto_pagado` decimal(10,2) NOT NULL,
  `estado_pago` enum('pendiente','pagado','rechazado','devuelto') COLLATE utf8mb4_general_ci DEFAULT 'pagado',
  `fecha_pago` datetime DEFAULT CURRENT_TIMESTAMP,
  `comprobante_numero` varchar(50) COLLATE utf8mb4_general_ci DEFAULT NULL,
  `comprobante_url` varchar(255) COLLATE utf8mb4_general_ci DEFAULT NULL,
  `observaciones` text COLLATE utf8mb4_general_ci,
  `procesado_por` int DEFAULT NULL COMMENT 'ID del admin que procesÃ³',
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `culqi_charge_id` varchar(100) COLLATE utf8mb4_general_ci DEFAULT NULL,
  `culqi_order_id` varchar(100) COLLATE utf8mb4_general_ci DEFAULT NULL,
  `culqi_response` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin
) ;

--
-- Volcado de datos para la tabla `pagos_inscripcion`
--

INSERT INTO `pagos_inscripcion` (`id`, `id_inscripcion`, `numero_pago`, `metodo_pago`, `monto_pagado`, `estado_pago`, `fecha_pago`, `comprobante_numero`, `comprobante_url`, `observaciones`, `procesado_por`, `created_at`, `culqi_charge_id`, `culqi_order_id`, `culqi_response`) VALUES
(5, 5, 1, 'efectivo', 149.99, 'pagado', '2026-01-20 15:53:01', NULL, NULL, 'Pago inicial - Inscripción manual por administrador', 14, '2026-01-20 14:53:01', NULL, NULL, NULL),
(6, 6, 1, 'efectivo', 50.00, 'pagado', '2026-01-20 17:45:49', NULL, NULL, 'Pago inicial - Inscripción manual por administrador', 1, '2026-01-20 16:45:49', NULL, NULL, NULL),
(7, 7, 1, 'efectivo', 149.99, 'pagado', '2026-01-20 22:41:48', NULL, NULL, 'Pago inicial - Inscripción manual por administrador', 1, '2026-01-20 21:41:48', NULL, NULL, NULL);

--
-- Disparadores `pagos_inscripcion`
--
DELIMITER $$
CREATE TRIGGER `actualizar_total_pagado` AFTER INSERT ON `pagos_inscripcion` FOR EACH ROW BEGIN
    UPDATE inscripciones_curso 
    SET 
        monto_total_pagado = (
            SELECT COALESCE(SUM(monto_pagado), 0) 
            FROM pagos_inscripcion 
            WHERE id_inscripcion = NEW.id_inscripcion 
            AND estado_pago = 'pagado'
        ),
        ultimo_metodo_pago = NEW.metodo_pago,
        estado_pago_general = CASE
            WHEN monto_total_pagado >= (SELECT COALESCE(precio_oferta, precio_real) FROM cursos WHERE id = id_curso) 
            THEN 'pagado'
            WHEN monto_total_pagado > 0 
            THEN 'pago_parcial'
            ELSE 'sin_pagar'
        END
    WHERE id = NEW.id_inscripcion$$
DELIMITER ;

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `preguntas_examen`
--

CREATE TABLE `preguntas_examen` (
  `id` int NOT NULL,
  `id_examen` int NOT NULL,
  `tipo_pregunta` enum('multiple','verdadero_falso','respuesta_corta','ensayo') COLLATE utf8mb4_general_ci NOT NULL,
  `pregunta` text COLLATE utf8mb4_general_ci NOT NULL,
  `opciones` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin COMMENT 'Para preguntas de opciÃ³n mÃºltiple',
  `respuesta_correcta` text COLLATE utf8mb4_general_ci,
  `retroalimentacion` text COLLATE utf8mb4_general_ci COMMENT 'ExplicaciÃ³n/feedback para el alumno sobre la respuesta correcta',
  `puntos` decimal(5,2) NOT NULL,
  `orden` int NOT NULL,
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP
) ;

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `progreso_clase`
--

CREATE TABLE `progreso_clase` (
  `id` int NOT NULL,
  `id_alumno` int NOT NULL,
  `id_clase` int NOT NULL,
  `completado` tinyint(1) DEFAULT '0',
  `porcentaje_visto` decimal(5,2) DEFAULT '0.00',
  `tiempo_visto_segundos` int DEFAULT '0',
  `fecha_inicio` datetime DEFAULT NULL,
  `fecha_completado` datetime DEFAULT NULL,
  `veces_vista` int DEFAULT '0',
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `respuestas_examen`
--

CREATE TABLE `respuestas_examen` (
  `id` int NOT NULL,
  `id_examen` int NOT NULL,
  `id_pregunta` int NOT NULL,
  `id_alumno` int NOT NULL,
  `respuesta` text COLLATE utf8mb4_general_ci,
  `puntos_obtenidos` decimal(5,2) DEFAULT NULL,
  `es_correcta` tinyint(1) DEFAULT NULL,
  `intento_numero` int DEFAULT '1',
  `fecha_respuesta` datetime DEFAULT CURRENT_TIMESTAMP,
  `tiempo_respuesta` int DEFAULT NULL COMMENT 'Segundos tardados',
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `rol_usuario`
--

CREATE TABLE `rol_usuario` (
  `id` int NOT NULL,
  `nombre` varchar(100) COLLATE utf8mb4_general_ci NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `rol_usuario`
--

INSERT INTO `rol_usuario` (`id`, `nombre`) VALUES
(1, 'SuperAdmin'),
(2, 'Admin'),
(3, 'Profesor'),
(4, 'Estudiante');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `usuarios`
--

CREATE TABLE `usuarios` (
  `id` int NOT NULL,
  `nombres` varchar(100) COLLATE utf8mb4_general_ci NOT NULL,
  `apellidos` varchar(100) COLLATE utf8mb4_general_ci NOT NULL,
  `dni` varchar(20) COLLATE utf8mb4_general_ci NOT NULL,
  `celular` varchar(20) COLLATE utf8mb4_general_ci DEFAULT NULL,
  `nivel` varchar(50) COLLATE utf8mb4_general_ci DEFAULT NULL,
  `area` varchar(50) COLLATE utf8mb4_general_ci DEFAULT NULL,
  `correo_electronico` varchar(100) COLLATE utf8mb4_general_ci NOT NULL,
  `password` varchar(255) COLLATE utf8mb4_general_ci NOT NULL,
  `imagen_perfil` varchar(255) COLLATE utf8mb4_general_ci DEFAULT NULL,
  `fecha_nacimiento` date DEFAULT NULL,
  `fecha_ultimo_acceso` datetime DEFAULT NULL,
  `rol_usuario_id` int NOT NULL,
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `descripcion` text COLLATE utf8mb4_general_ci
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `usuarios`
--

INSERT INTO `usuarios` (`id`, `nombres`, `apellidos`, `dni`, `celular`, `nivel`, `area`, `correo_electronico`, `password`, `imagen_perfil`, `fecha_nacimiento`, `fecha_ultimo_acceso`, `rol_usuario_id`, `created_at`, `updated_at`, `descripcion`) VALUES
(1, 'Elton Dennis', 'Cabrera Sanchez', '12345678', '971848699', 'Superior', 'Administración', 'admin@plataforma.com', '$2b$12$a6O0Q0GImNywrtpIVrwg2.HniwT.wiKPPkvdKJy5Fb9waM.6xn/v.', NULL, NULL, '2026-02-07 17:58:33', 1, '2025-09-19 01:58:05', '2026-02-07 16:58:33', NULL),
(2, 'Admin', 'prueba', '87654321', '987654322', 'Superior', 'EducaciÃ³n', 'maria@plataforma.com', '$2b$12$B8FUVCTsOf3rqVXwguc0g.Yp9CozrntFhodccfKtg6ONyIO0erGku', NULL, NULL, NULL, 2, '2025-09-19 01:58:05', '2026-01-10 02:12:13', NULL),
(8, 'Piero Carusso', 'Jauregui Urtecho', '75886706', '904316174', 'Primaria', 'MatemÃ¡ticas', 'pierocarusso12@gmail.com', '$2b$12$LTjFCOdXl7TCOb0s9qRIceznoF9TtlQ/bfLvXGng6qlxSLcH.q4ky', 'uploads/profile_images/39b4e1a7-75c8-4253-8f4e-30b92b74309b.jpg', '1996-10-12', '2026-01-29 17:51:33', 4, '2025-10-05 21:09:17', '2026-01-29 16:51:33', NULL),
(14, 'Anabel ', 'Diaz Vargas', '75695449', '', NULL, NULL, 'anabeldiazvargas618@gmail.com', '$2b$12$KKl2Lyst6XZPl9U0Ze9/.OyiCTnf1yj/XFVJMVwq5cQTgkmaRN0ny', NULL, NULL, '2026-01-21 21:35:50', 2, '2026-01-10 02:27:15', '2026-01-21 20:35:50', NULL),
(16, 'LUIS', 'DAVILA VARGAS', '45546496', '966533148', NULL, NULL, 'luisdavila15@gmail.com', '$2b$12$rmGeR.urUSK339/9qroZjOFI36805WCFpdy3tApbONN8xBzj9CLIO', NULL, '1888-02-10', '2026-01-20 22:34:10', 3, '2026-01-20 14:23:58', '2026-01-20 21:34:10', NULL),
(17, 'JEUNA', 'DIAZ VARGAS', '77665546', '925874555', NULL, NULL, 'jeuna30@gmail.com', '$2b$12$tddjy74p0iPH7VV64m1zruIQSt2CkMdcbyFwNQlGBLhDRekOliUt6', NULL, '1998-02-10', NULL, 4, '2026-01-20 14:52:21', '2026-01-20 14:52:21', NULL),
(18, 'ELTON DENNIS', 'CABRERA SANCHEZ', '123456', '0000', NULL, NULL, 'eltoncabrerasanchez@gmail.com', '$2b$12$mxHrLU.3EJjp5Yv.HqH82uyt..UcihcLVatdu5nS1vBaNl9wbU9gK', NULL, '1991-02-12', '2026-02-07 17:59:42', 3, '2026-01-20 15:39:17', '2026-02-07 16:59:42', NULL),
(19, 'ELTON', 'CABRERA ', '46943184', '00000000', NULL, NULL, 'eltondenniscabrerasanchez@gmail.com', '$2b$12$8SSA2fulRunsbq8gkSsJH./gkEIKpoobK4q8xSKecVYgqs3ZseWEy', NULL, '1995-04-23', '2026-02-07 18:00:29', 4, '2026-01-20 16:44:06', '2026-02-07 17:00:29', NULL),
(20, 'Carlos', 'sanchez', '46943183', '971848699', 'Inicial', 'Psicomotricidad', 'prueba@gmail.com', '$2b$12$gsdF6oarHW/u.BCBDbH2feF60grLoDvwyvbrL0SUbrUyu3VagompO', NULL, NULL, '2026-01-23 06:06:02', 4, '2026-01-23 05:05:44', '2026-01-23 05:06:02', NULL);

--
-- Índices para tablas volcadas
--

--
-- Indices de la tabla `anuncios_trabajo`
--
ALTER TABLE `anuncios_trabajo`
  ADD PRIMARY KEY (`id`);

--
-- Indices de la tabla `asignaciones_profesor_curso`
--
ALTER TABLE `asignaciones_profesor_curso`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `unique_profesor_curso_activo` (`id_profesor`,`id_curso`,`estado`),
  ADD KEY `id_curso` (`id_curso`);

--
-- Indices de la tabla `asistencias`
--
ALTER TABLE `asistencias`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `unique_asistencia` (`id_clase`,`id_alumno`,`fecha_clase`),
  ADD KEY `idx_alumno` (`id_alumno`),
  ADD KEY `idx_clase` (`id_clase`),
  ADD KEY `idx_horario` (`id_horario_clase`);

--
-- Indices de la tabla `banners`
--
ALTER TABLE `banners`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_activo` (`activo`),
  ADD KEY `idx_orden` (`orden`);

--
-- Indices de la tabla `bloques_horario`
--
ALTER TABLE `bloques_horario`
  ADD PRIMARY KEY (`id`);

--
-- Indices de la tabla `calificaciones_examen`
--
ALTER TABLE `calificaciones_examen`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `unique_calificacion` (`id_examen`,`id_alumno`,`intento_numero`),
  ADD KEY `idx_alumno` (`id_alumno`);

--
-- Indices de la tabla `categorias`
--
ALTER TABLE `categorias`
  ADD PRIMARY KEY (`id`);

--
-- Indices de la tabla `clases`
--
ALTER TABLE `clases`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_modulo` (`id_modulo`),
  ADD KEY `idx_asignacion` (`id_asignacion`);

--
-- Indices de la tabla `clases_vistas`
--
ALTER TABLE `clases_vistas`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `unique_clase_alumno` (`id_clase`,`id_alumno`),
  ADD KEY `idx_clases_vistas_alumno` (`id_alumno`),
  ADD KEY `idx_clases_vistas_clase` (`id_clase`);

--
-- Indices de la tabla `cursos`
--
ALTER TABLE `cursos`
  ADD PRIMARY KEY (`id`),
  ADD KEY `categoria_id` (`categoria_id`);

--
-- Indices de la tabla `dias_semana`
--
ALTER TABLE `dias_semana`
  ADD PRIMARY KEY (`id`);

--
-- Indices de la tabla `examenes`
--
ALTER TABLE `examenes`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_curso` (`id_curso`),
  ADD KEY `idx_modulo` (`id_modulo`),
  ADD KEY `idx_profesor` (`id_profesor`),
  ADD KEY `idx_asignacion` (`id_asignacion`);

--
-- Indices de la tabla `foros`
--
ALTER TABLE `foros`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_curso` (`id_curso`),
  ADD KEY `idx_modulo` (`id_modulo`),
  ADD KEY `idx_creador` (`id_creador`),
  ADD KEY `idx_foros_asignacion` (`id_asignacion`),
  ADD KEY `idx_foros_clase` (`id_clase`);

--
-- Indices de la tabla `horarios_clase`
--
ALTER TABLE `horarios_clase`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_asignacion_dia` (`id_asignacion`,`dia_semana`),
  ADD KEY `idx_dia_hora` (`dia_semana`,`hora_inicio`,`hora_fin`);

--
-- Indices de la tabla `inscripciones_curso`
--
ALTER TABLE `inscripciones_curso`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `unique_alumno_curso_asignacion` (`id_alumno`,`id_curso`,`id_asignacion`),
  ADD KEY `idx_alumno` (`id_alumno`),
  ADD KEY `idx_curso` (`id_curso`),
  ADD KEY `idx_inscripcion_asignacion` (`id_asignacion`);

--
-- Indices de la tabla `material_clase`
--
ALTER TABLE `material_clase`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_clase` (`id_clase`);

--
-- Indices de la tabla `mensajes_foro`
--
ALTER TABLE `mensajes_foro`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_foro` (`id_foro`),
  ADD KEY `idx_usuario` (`id_usuario`),
  ADD KEY `idx_padre` (`id_mensaje_padre`);

--
-- Indices de la tabla `mensajes_personalizados`
--
ALTER TABLE `mensajes_personalizados`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_dirigido_a` (`dirigido_a`),
  ADD KEY `idx_activo` (`activo`),
  ADD KEY `idx_fecha_inicio` (`fecha_inicio`),
  ADD KEY `idx_fecha_fin` (`fecha_fin`),
  ADD KEY `fk_mensajes_created_by` (`created_by`);

--
-- Indices de la tabla `mensajes_vistos`
--
ALTER TABLE `mensajes_vistos`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `unique_mensaje_usuario` (`mensaje_id`,`usuario_id`),
  ADD KEY `idx_mensaje` (`mensaje_id`),
  ADD KEY `idx_usuario` (`usuario_id`);

--
-- Indices de la tabla `modulos_curso`
--
ALTER TABLE `modulos_curso`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `unique_curso_numero` (`id_curso`,`numero_modulo`),
  ADD KEY `idx_curso` (`id_curso`);

--
-- Indices de la tabla `noticias`
--
ALTER TABLE `noticias`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_categoria` (`categoria`),
  ADD KEY `idx_dirigido_a` (`dirigido_a`),
  ADD KEY `idx_publicado` (`publicado`),
  ADD KEY `idx_destacado` (`destacado`),
  ADD KEY `idx_fecha_publicacion` (`fecha_publicacion`),
  ADD KEY `fk_noticias_created_by` (`created_by`);

--
-- Indices de la tabla `pagos_inscripcion`
--
ALTER TABLE `pagos_inscripcion`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_inscripcion` (`id_inscripcion`),
  ADD KEY `idx_estado` (`estado_pago`),
  ADD KEY `idx_fecha` (`fecha_pago`),
  ADD KEY `pagos_inscripcion_ibfk_2` (`procesado_por`);

--
-- Indices de la tabla `preguntas_examen`
--
ALTER TABLE `preguntas_examen`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_examen` (`id_examen`);

--
-- Indices de la tabla `progreso_clase`
--
ALTER TABLE `progreso_clase`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `unique_progreso` (`id_alumno`,`id_clase`),
  ADD KEY `idx_clase` (`id_clase`);

--
-- Indices de la tabla `respuestas_examen`
--
ALTER TABLE `respuestas_examen`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `unique_respuesta` (`id_pregunta`,`id_alumno`,`intento_numero`),
  ADD KEY `idx_examen` (`id_examen`),
  ADD KEY `idx_alumno` (`id_alumno`);

--
-- Indices de la tabla `rol_usuario`
--
ALTER TABLE `rol_usuario`
  ADD PRIMARY KEY (`id`);

--
-- Indices de la tabla `usuarios`
--
ALTER TABLE `usuarios`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `dni` (`dni`),
  ADD UNIQUE KEY `correo_electronico` (`correo_electronico`),
  ADD KEY `rol_usuario_id` (`rol_usuario_id`);

--
-- AUTO_INCREMENT de las tablas volcadas
--

--
-- AUTO_INCREMENT de la tabla `anuncios_trabajo`
--
ALTER TABLE `anuncios_trabajo`
  MODIFY `id` int NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de la tabla `asignaciones_profesor_curso`
--
ALTER TABLE `asignaciones_profesor_curso`
  MODIFY `id` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=12;

--
-- AUTO_INCREMENT de la tabla `asistencias`
--
ALTER TABLE `asistencias`
  MODIFY `id` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=4;

--
-- AUTO_INCREMENT de la tabla `banners`
--
ALTER TABLE `banners`
  MODIFY `id` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=3;

--
-- AUTO_INCREMENT de la tabla `bloques_horario`
--
ALTER TABLE `bloques_horario`
  MODIFY `id` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=11;

--
-- AUTO_INCREMENT de la tabla `calificaciones_examen`
--
ALTER TABLE `calificaciones_examen`
  MODIFY `id` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=12;

--
-- AUTO_INCREMENT de la tabla `categorias`
--
ALTER TABLE `categorias`
  MODIFY `id` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=15;

--
-- AUTO_INCREMENT de la tabla `clases`
--
ALTER TABLE `clases`
  MODIFY `id` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=15;

--
-- AUTO_INCREMENT de la tabla `clases_vistas`
--
ALTER TABLE `clases_vistas`
  MODIFY `id` int NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de la tabla `cursos`
--
ALTER TABLE `cursos`
  MODIFY `id` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=30;

--
-- AUTO_INCREMENT de la tabla `dias_semana`
--
ALTER TABLE `dias_semana`
  MODIFY `id` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=8;

--
-- AUTO_INCREMENT de la tabla `examenes`
--
ALTER TABLE `examenes`
  MODIFY `id` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=13;

--
-- AUTO_INCREMENT de la tabla `foros`
--
ALTER TABLE `foros`
  MODIFY `id` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=6;

--
-- AUTO_INCREMENT de la tabla `horarios_clase`
--
ALTER TABLE `horarios_clase`
  MODIFY `id` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=18;

--
-- AUTO_INCREMENT de la tabla `inscripciones_curso`
--
ALTER TABLE `inscripciones_curso`
  MODIFY `id` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=8;

--
-- AUTO_INCREMENT de la tabla `material_clase`
--
ALTER TABLE `material_clase`
  MODIFY `id` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=33;

--
-- AUTO_INCREMENT de la tabla `mensajes_foro`
--
ALTER TABLE `mensajes_foro`
  MODIFY `id` int NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de la tabla `mensajes_personalizados`
--
ALTER TABLE `mensajes_personalizados`
  MODIFY `id` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=5;

--
-- AUTO_INCREMENT de la tabla `mensajes_vistos`
--
ALTER TABLE `mensajes_vistos`
  MODIFY `id` int NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de la tabla `modulos_curso`
--
ALTER TABLE `modulos_curso`
  MODIFY `id` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=22;

--
-- AUTO_INCREMENT de la tabla `noticias`
--
ALTER TABLE `noticias`
  MODIFY `id` int NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de la tabla `pagos_inscripcion`
--
ALTER TABLE `pagos_inscripcion`
  MODIFY `id` int NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de la tabla `preguntas_examen`
--
ALTER TABLE `preguntas_examen`
  MODIFY `id` int NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de la tabla `progreso_clase`
--
ALTER TABLE `progreso_clase`
  MODIFY `id` int NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de la tabla `respuestas_examen`
--
ALTER TABLE `respuestas_examen`
  MODIFY `id` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=38;

--
-- AUTO_INCREMENT de la tabla `rol_usuario`
--
ALTER TABLE `rol_usuario`
  MODIFY `id` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=5;

--
-- AUTO_INCREMENT de la tabla `usuarios`
--
ALTER TABLE `usuarios`
  MODIFY `id` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=21;

--
-- Restricciones para tablas volcadas
--

--
-- Filtros para la tabla `asignaciones_profesor_curso`
--
ALTER TABLE `asignaciones_profesor_curso`
  ADD CONSTRAINT `asignaciones_profesor_curso_ibfk_1` FOREIGN KEY (`id_profesor`) REFERENCES `usuarios` (`id`) ON DELETE CASCADE,
  ADD CONSTRAINT `asignaciones_profesor_curso_ibfk_2` FOREIGN KEY (`id_curso`) REFERENCES `cursos` (`id`) ON DELETE CASCADE;

--
-- Filtros para la tabla `asistencias`
--
ALTER TABLE `asistencias`
  ADD CONSTRAINT `asistencias_ibfk_1` FOREIGN KEY (`id_clase`) REFERENCES `clases` (`id`) ON DELETE CASCADE,
  ADD CONSTRAINT `asistencias_ibfk_2` FOREIGN KEY (`id_alumno`) REFERENCES `usuarios` (`id`) ON DELETE CASCADE,
  ADD CONSTRAINT `asistencias_ibfk_3` FOREIGN KEY (`id_horario_clase`) REFERENCES `horarios_clase` (`id`) ON DELETE SET NULL;

--
-- Filtros para la tabla `calificaciones_examen`
--
ALTER TABLE `calificaciones_examen`
  ADD CONSTRAINT `calificaciones_examen_ibfk_1` FOREIGN KEY (`id_examen`) REFERENCES `examenes` (`id`) ON DELETE CASCADE,
  ADD CONSTRAINT `calificaciones_examen_ibfk_2` FOREIGN KEY (`id_alumno`) REFERENCES `usuarios` (`id`) ON DELETE CASCADE;

--
-- Filtros para la tabla `clases`
--
ALTER TABLE `clases`
  ADD CONSTRAINT `clases_ibfk_1` FOREIGN KEY (`id_modulo`) REFERENCES `modulos_curso` (`id`) ON DELETE CASCADE,
  ADD CONSTRAINT `fk_clases_asignacion` FOREIGN KEY (`id_asignacion`) REFERENCES `asignaciones_profesor_curso` (`id`) ON DELETE CASCADE;

--
-- Filtros para la tabla `clases_vistas`
--
ALTER TABLE `clases_vistas`
  ADD CONSTRAINT `clases_vistas_ibfk_1` FOREIGN KEY (`id_clase`) REFERENCES `clases` (`id`) ON DELETE CASCADE,
  ADD CONSTRAINT `clases_vistas_ibfk_2` FOREIGN KEY (`id_alumno`) REFERENCES `usuarios` (`id`) ON DELETE CASCADE;

--
-- Filtros para la tabla `cursos`
--
ALTER TABLE `cursos`
  ADD CONSTRAINT `cursos_ibfk_1` FOREIGN KEY (`categoria_id`) REFERENCES `categorias` (`id`);

--
-- Filtros para la tabla `examenes`
--
ALTER TABLE `examenes`
  ADD CONSTRAINT `examenes_ibfk_1` FOREIGN KEY (`id_curso`) REFERENCES `cursos` (`id`) ON DELETE CASCADE,
  ADD CONSTRAINT `examenes_ibfk_2` FOREIGN KEY (`id_modulo`) REFERENCES `modulos_curso` (`id`) ON DELETE SET NULL,
  ADD CONSTRAINT `examenes_ibfk_3` FOREIGN KEY (`id_profesor`) REFERENCES `usuarios` (`id`) ON DELETE CASCADE,
  ADD CONSTRAINT `fk_examenes_asignacion` FOREIGN KEY (`id_asignacion`) REFERENCES `asignaciones_profesor_curso` (`id`) ON DELETE CASCADE;

--
-- Filtros para la tabla `foros`
--
ALTER TABLE `foros`
  ADD CONSTRAINT `fk_foros_asignacion` FOREIGN KEY (`id_asignacion`) REFERENCES `asignaciones_profesor_curso` (`id`) ON DELETE CASCADE,
  ADD CONSTRAINT `fk_foros_clase` FOREIGN KEY (`id_clase`) REFERENCES `clases` (`id`) ON DELETE SET NULL,
  ADD CONSTRAINT `foros_ibfk_1` FOREIGN KEY (`id_curso`) REFERENCES `cursos` (`id`) ON DELETE CASCADE,
  ADD CONSTRAINT `foros_ibfk_2` FOREIGN KEY (`id_modulo`) REFERENCES `modulos_curso` (`id`) ON DELETE SET NULL,
  ADD CONSTRAINT `foros_ibfk_3` FOREIGN KEY (`id_creador`) REFERENCES `usuarios` (`id`) ON DELETE CASCADE;

--
-- Filtros para la tabla `horarios_clase`
--
ALTER TABLE `horarios_clase`
  ADD CONSTRAINT `horarios_clase_ibfk_1` FOREIGN KEY (`id_asignacion`) REFERENCES `asignaciones_profesor_curso` (`id`) ON DELETE CASCADE;

--
-- Filtros para la tabla `inscripciones_curso`
--
ALTER TABLE `inscripciones_curso`
  ADD CONSTRAINT `fk_inscripciones_asignacion` FOREIGN KEY (`id_asignacion`) REFERENCES `asignaciones_profesor_curso` (`id`) ON DELETE CASCADE,
  ADD CONSTRAINT `inscripciones_curso_ibfk_1` FOREIGN KEY (`id_alumno`) REFERENCES `usuarios` (`id`) ON DELETE CASCADE,
  ADD CONSTRAINT `inscripciones_curso_ibfk_2` FOREIGN KEY (`id_curso`) REFERENCES `cursos` (`id`) ON DELETE CASCADE;

--
-- Filtros para la tabla `material_clase`
--
ALTER TABLE `material_clase`
  ADD CONSTRAINT `material_clase_ibfk_1` FOREIGN KEY (`id_clase`) REFERENCES `clases` (`id`) ON DELETE CASCADE;

--
-- Filtros para la tabla `mensajes_foro`
--
ALTER TABLE `mensajes_foro`
  ADD CONSTRAINT `mensajes_foro_ibfk_1` FOREIGN KEY (`id_foro`) REFERENCES `foros` (`id`) ON DELETE CASCADE,
  ADD CONSTRAINT `mensajes_foro_ibfk_2` FOREIGN KEY (`id_usuario`) REFERENCES `usuarios` (`id`) ON DELETE CASCADE,
  ADD CONSTRAINT `mensajes_foro_ibfk_3` FOREIGN KEY (`id_mensaje_padre`) REFERENCES `mensajes_foro` (`id`) ON DELETE SET NULL;

--
-- Filtros para la tabla `mensajes_personalizados`
--
ALTER TABLE `mensajes_personalizados`
  ADD CONSTRAINT `fk_mensajes_created_by` FOREIGN KEY (`created_by`) REFERENCES `usuarios` (`id`) ON DELETE CASCADE;

--
-- Filtros para la tabla `mensajes_vistos`
--
ALTER TABLE `mensajes_vistos`
  ADD CONSTRAINT `fk_mensajes_vistos_mensaje` FOREIGN KEY (`mensaje_id`) REFERENCES `mensajes_personalizados` (`id`) ON DELETE CASCADE,
  ADD CONSTRAINT `fk_mensajes_vistos_usuario` FOREIGN KEY (`usuario_id`) REFERENCES `usuarios` (`id`) ON DELETE CASCADE;

--
-- Filtros para la tabla `modulos_curso`
--
ALTER TABLE `modulos_curso`
  ADD CONSTRAINT `modulos_curso_ibfk_1` FOREIGN KEY (`id_curso`) REFERENCES `cursos` (`id`) ON DELETE CASCADE;

--
-- Filtros para la tabla `noticias`
--
ALTER TABLE `noticias`
  ADD CONSTRAINT `fk_noticias_created_by` FOREIGN KEY (`created_by`) REFERENCES `usuarios` (`id`) ON DELETE CASCADE;

--
-- Filtros para la tabla `pagos_inscripcion`
--
ALTER TABLE `pagos_inscripcion`
  ADD CONSTRAINT `pagos_inscripcion_ibfk_1` FOREIGN KEY (`id_inscripcion`) REFERENCES `inscripciones_curso` (`id`) ON DELETE CASCADE,
  ADD CONSTRAINT `pagos_inscripcion_ibfk_2` FOREIGN KEY (`procesado_por`) REFERENCES `usuarios` (`id`) ON DELETE SET NULL;

--
-- Filtros para la tabla `preguntas_examen`
--
ALTER TABLE `preguntas_examen`
  ADD CONSTRAINT `preguntas_examen_ibfk_1` FOREIGN KEY (`id_examen`) REFERENCES `examenes` (`id`) ON DELETE CASCADE;

--
-- Filtros para la tabla `progreso_clase`
--
ALTER TABLE `progreso_clase`
  ADD CONSTRAINT `progreso_clase_ibfk_1` FOREIGN KEY (`id_alumno`) REFERENCES `usuarios` (`id`) ON DELETE CASCADE,
  ADD CONSTRAINT `progreso_clase_ibfk_2` FOREIGN KEY (`id_clase`) REFERENCES `clases` (`id`) ON DELETE CASCADE;

--
-- Filtros para la tabla `respuestas_examen`
--
ALTER TABLE `respuestas_examen`
  ADD CONSTRAINT `respuestas_examen_ibfk_1` FOREIGN KEY (`id_examen`) REFERENCES `examenes` (`id`) ON DELETE CASCADE,
  ADD CONSTRAINT `respuestas_examen_ibfk_2` FOREIGN KEY (`id_pregunta`) REFERENCES `preguntas_examen` (`id`) ON DELETE CASCADE,
  ADD CONSTRAINT `respuestas_examen_ibfk_3` FOREIGN KEY (`id_alumno`) REFERENCES `usuarios` (`id`) ON DELETE CASCADE;

--
-- Filtros para la tabla `usuarios`
--
ALTER TABLE `usuarios`
  ADD CONSTRAINT `usuarios_ibfk_1` FOREIGN KEY (`rol_usuario_id`) REFERENCES `rol_usuario` (`id`);
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
