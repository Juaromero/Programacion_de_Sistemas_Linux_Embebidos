/***************************************************************************//**
 * @file app.c
 * @brief Application code
 *******************************************************************************
 * # License
 * <b>Copyright 2024 Silicon Laboratories Inc. www.silabs.com</b>
 *******************************************************************************
 *
 * SPDX-License-Identifier: Zlib
 *
 * The licensor of this software is Silicon Laboratories Inc.
 *
 * This software is provided 'as-is', without any express or implied
 * warranty. In no event will the authors be held liable for any damages
 * arising from the use of this software.
 *
 * Permission is granted to anyone to use this software for any purpose,
 * including commercial applications, and to alter it and redistribute it
 * freely, subject to the following restrictions:
 *
 * 1. The origin of this software must not be misrepresented; you must not
 *    claim that you wrote the original software. If you use this software
 *    in a product, an acknowledgment in the product documentation would be
 *    appreciated but is not required.
 * 2. Altered source versions must be plainly marked as such, and must not be
 *    misrepresented as being the original software.
 * 3. This notice may not be removed or altered from any source distribution.
 *
 ******************************************************************************/
// -----------------------------------------------------------------------------
//                                   Includes
// -----------------------------------------------------------------------------
#include <stdio.h>
#include <inttypes.h>

#include "app.h"
#include "sl_wisun_api.h"
// -----------------------------------------------------------------------------
//                              Macros and Typedefs
// -----------------------------------------------------------------------------

// WILINK (8-dic-2026): ajustes de conexión. Se dejan en el valor de fábrica
// la sensibilidad del radio y las muestras de ETX: en el stack 2.13.1 la
// sensibilidad actúa como piso de recepción (no como filtro de padres) y la
// elección de padre se deja a RPL/MRHOF. Lo que ayuda a escoger un repetidor
// es la ubicación de los equipos (margen de señal por salto), no un filtro.

// Minutos sin contacto con el centro antes de buscar otra red (por defecto 60).
#define WILINK_PAN_TIMEOUT_M          10  // [T7] 10 min sin oír su PAN → vuelve a buscar red
// 0 = al arrancar, volver a buscar padre en vez de reutilizar el de la
// conexión anterior; además el stack no carga de NVM los padres viejos
// (7-dic: tras reiniciarlo, d0de volvió a su padre viejo sin evaluar a los
// repetidores).
#define WILINK_ALLOW_DISCOVERY_SKIP   0  // [T7] al arrancar, busca padre de nuevo (no reutiliza el viejo)
// Segundos que el padre guarda el registro de la dirección del radio (por
// defecto 2220 s = 37 min). El radio renueva el registro antes de que venza
// y así comprueba que su padre sigue vivo: con 37 min, al caer el padre el
// radio tardaba ~36 min en notarlo (8-dic, IT-05). Con 300 s debería notarlo
// en minutos y escoger otro padre por RPL («refresco agresivo» de ruta).
#define WILINK_REGISTRATION_LIFETIME_S 300  // [T7/T11] registro con el padre 300 s (defecto 2220 s, falla F4)

// -----------------------------------------------------------------------------
//                          Static Function Declarations
// -----------------------------------------------------------------------------
static void wilink_ajustes_padre(void);

// -----------------------------------------------------------------------------
//                                Global Variables
// -----------------------------------------------------------------------------

// -----------------------------------------------------------------------------
//                                Static Variables
// -----------------------------------------------------------------------------

// -----------------------------------------------------------------------------
//                          Public Function Definitions
// -----------------------------------------------------------------------------
/* App task function */
void app_task(void *args)
{
  (void) args;

  // ajustes de WILINK antes de unirse (no se guardan en NVM: se aplican en
  // cada arranque)
  wilink_ajustes_padre();  // [T7] ajustes propios ANTES de unirse a la red

  // connect to the wisun network
  sl_wisun_app_core_util_connect_and_wait();  // [T6/T11] se une a la red (descubrir → EAPOL → DHCPv6 → RPL)

  while (1) {
    ///////////////////////////////////////////////////////////////////////////
    // Put your application code here!                                       //
    ///////////////////////////////////////////////////////////////////////////
    sl_wisun_app_core_util_dispatch_thread();
  }
}

// -----------------------------------------------------------------------------
//                          Static Function Definitions
// -----------------------------------------------------------------------------
static void wilink_ajustes_padre(void)
{
  sl_status_t ret;
  uint8_t pan_timeout = WILINK_PAN_TIMEOUT_M;
  uint8_t discovery_skip = WILINK_ALLOW_DISCOVERY_SKIP;
  uint16_t registration_lifetime = WILINK_REGISTRATION_LIFETIME_S;

  ret = sl_wisun_set_option(SL_WISUN_OPTION_PAN_TIMEOUT_M,  // [T7] aplica el PAN timeout
                            &pan_timeout, sizeof(pan_timeout));
  printf("[WILINK] PAN timeout = %u min: %s (0x%04" PRIx32 ")\n",
         pan_timeout, ret == SL_STATUS_OK ? "OK" : "ERROR", (uint32_t) ret);

  ret = sl_wisun_set_option(SL_WISUN_OPTION_ALLOW_DISCOVERY_SKIP,  // [T7] aplica la búsqueda de padre nueva
                            &discovery_skip, sizeof(discovery_skip));
  printf("[WILINK] reutilizar padre anterior = %u: %s (0x%04" PRIx32 ")\n",
         discovery_skip, ret == SL_STATUS_OK ? "OK" : "ERROR", (uint32_t) ret);

  ret = sl_wisun_set_option(SL_WISUN_OPTION_REGISTRATION_LIFETIME_S,  // [T7] aplica el tiempo de registro
                            &registration_lifetime,
                            sizeof(registration_lifetime));
  printf("[WILINK] registro con el padre = %u s: %s (0x%04" PRIx32 ")\n",
         registration_lifetime, ret == SL_STATUS_OK ? "OK" : "ERROR",
         (uint32_t) ret);
}
