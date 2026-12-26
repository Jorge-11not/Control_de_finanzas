from datetime import datetime
import sqlite3
import flet as ft


class FinanceAppFlet:

  def __init__(self, page: ft.Page):
    # Configuracion basica de la ventana
    self.page = page
    self.page.title = "FinanzasApp • Mobile & Desktop"
    self.page.theme_mode = ft.ThemeMode.DARK
    self.page.padding = 20
    self.page.scroll = ft.ScrollMode.AUTO

    # Arrancamos la base de datos y dibujamos la pantalla
    self.init_db()
    self.create_widgets()
    self.load_data()

    # Para cerrar la base de datos cuando se cierre la app
    self.page.on_disconnect = lambda _: self.close_db()

  def init_db(self):
    # Creamos o abrimos el archivo de la base de datos
    self.conn = sqlite3.connect("finanzas_flet.db", check_same_thread=False)
    self.cursor = self.conn.cursor()

    # Creamos la tabla si no existe todavia
    self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS transacciones (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tipo TEXT NOT NULL,
                monto REAL NOT NULL,
                categoria TEXT NOT NULL,
                fecha TEXT NOT NULL
            )
        """)
    self.conn.commit()

  def close_db(self):
    # Cierra la conexion si esta abierta
    if hasattr(self, "conn") and self.conn:
      self.conn.close()

  def create_widgets(self):
    # Titulo principal
    self.page.add(
        ft.Text(
            "Control de Finanzas", size=22, weight=ft.FontWeight.BOLD, color="green"
        )
    )

    # Textos donde vamos a ir cambiando los numeros de arriba
    self.txt_balance = ft.Text("$0.00", size=16, weight=ft.FontWeight.BOLD)
    self.txt_ingresos = ft.Text("$0.00", size=13, color="green")
    self.txt_gastos = ft.Text("$0.00", size=13, color="red")

    # Las 3 cajitas de arriba (Balance, Ingresos y Gastos)
    resumen_row = ft.Row(
        [
            ft.Container(
                content=ft.Column(
                    [ft.Text("Balance", size=10, color="grey"), self.txt_balance]
                ),
                padding=10,
                bgcolor="#2b2b2b",
                border_radius=8,
                expand=True,
            ),
            ft.Container(
                content=ft.Column(
                    [
                        ft.Text("Ingresos", size=10, color="grey"),
                        self.txt_ingresos,
                    ]
                ),
                padding=10,
                bgcolor="#2b2b2b",
                border_radius=8,
                expand=True,
            ),
            ft.Container(
                content=ft.Column(
                    [ft.Text("Gastos", size=10, color="grey"), self.txt_gastos]
                ),
                padding=10,
                bgcolor="#2b2b2b",
                border_radius=8,
                expand=True,
            ),
        ],
        spacing=10,
    )
    self.page.add(resumen_row)

    # Campos del formulario para meter datos nuevos
    self.tipo_dropdown = ft.Dropdown(
        label="Tipo",
        value="Gasto",
        options=[ft.dropdown.Option("Gasto"), ft.dropdown.Option("Ingreso")],
        border_color="green",
    )

    self.monto_input = ft.TextField(
        label="Monto ($)",
        keyboard_type=ft.KeyboardType.NUMBER,
        border_color="green",
    )

    self.cat_input = ft.TextField(
        label="Categoría (ej. Comida)", border_color="green"
    )

    # Por si la version de flet usa Icons con mayuscula o minuscula
    icon_add = getattr(getattr(ft, "Icons", None) or ft.icons, "ADD", None)

    btn_guardar = ft.ElevatedButton(
        text="Registrar Movimiento",
        icon=icon_add,
        on_click=self.add_transaction,
        bgcolor="green",
        color="white",
        width=float("inf"),
    )

    # Cajita oscura que agrupa todo el formulario
    form_container = ft.Container(
        content=ft.Column(
            [
                ft.Text("Nueva Transacción", size=15, weight=ft.FontWeight.W_500),
                self.tipo_dropdown,
                self.monto_input,
                self.cat_input,
                btn_guardar,
            ],
            spacing=10,
        ),
        padding=15,
        bgcolor="#1e1e1e",
        border_radius=10,
        margin=ft.margin.symmetric(vertical=10),
    )
    self.page.add(form_container)

    # Seccion de abajo para ver lo que ya se guardo
    self.page.add(
        ft.Text(
            "Historial Reciente", size=15, weight=ft.FontWeight.BOLD, color="white"
        )
    )

    # Lista con scroll para los movimientos
    self.history_list = ft.ListView(expand=1, spacing=5, padding=0)
    self.page.add(
        ft.Container(content=self.history_list, height=200, border_radius=8)
    )

  def add_transaction(self, e):
    # Agarramos lo que escribio el usuario y quitamos espacios de mas
    tipo = self.tipo_dropdown.value or "Gasto"
    # Cambiamos coma por punto por si escriben decimales con coma
    monto_str = (self.monto_input.value or "").strip().replace(",", ".")
    categoria = (self.cat_input.value or "").strip()

    # Revisamos que no falte ningun campo
    if not monto_str or not categoria:
      self.show_snack("Por favor completa todos los campos.")
      return

    # Intentamos pasar el monto a numero y que no sea negativo ni cero
    try:
      monto = float(monto_str)
      if monto <= 0:
        raise ValueError
    except ValueError:
      self.show_snack("El monto debe ser un número válido mayor a 0.")
      return

    # Guardamos la fecha y hora actual
    fecha = datetime.now().strftime("%Y-%m-%d %H:%M")

    # Metemos el registro en SQLite
    self.cursor.execute(
        "INSERT INTO transacciones (tipo, monto, categoria, fecha) VALUES (?, ?, ?, ?)",
        (tipo, monto, categoria, fecha),
    )
    self.conn.commit()

    # Limpiamos los inputs para el siguiente registro
    self.monto_input.value = ""
    self.cat_input.value = ""
    self.monto_input.update()
    self.cat_input.update()

    # Recargamos la lista y avisamos que si se guardo
    self.load_data()
    self.show_snack("¡Transacción registrada con éxito!")

  def load_data(self):
    # Limpiamos la lista antes de volver a llenarla
    self.history_list.controls.clear()

    # Traemos todo de la base de datos, lo mas nuevo primero
    self.cursor.execute(
        "SELECT tipo, monto, categoria, fecha FROM transacciones ORDER BY id DESC"
    )
    rows = self.cursor.fetchall()

    total_ingresos = 0.0
    total_gastos = 0.0

    # Si no hay nada todavia, mostramos un mensajito
    if not rows:
      self.history_list.controls.append(
          ft.Text("Aún no hay movimientos.", color="grey", italic=True)
      )
    else:
      # Recorremos cada fila y vamos sumando
      for tipo, monto, categoria, fecha in rows:
        if tipo == "Ingreso":
          total_ingresos += monto
          color = "green"
          signo = "+"
        else:
          total_gastos += monto
          color = "red"
          signo = "-"

        # Tarjeta para cada movimiento en la lista
        item = ft.Container(
            content=ft.Row(
                [
                    ft.Column(
                        [
                            ft.Text(categoria, weight=ft.FontWeight.BOLD, size=12),
                            ft.Text(fecha, size=9, color="grey"),
                        ],
                        spacing=2,
                    ),
                    ft.Text(
                        f"{signo}${monto:.2f}",
                        weight=ft.FontWeight.BOLD,
                        size=13,
                        color=color,
                    ),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
            padding=8,
            bgcolor="#2b2b2b",
            border_radius=6,
        )
        self.history_list.controls.append(item)

    # Calculamos el balance y cambiamos el color segun si es positivo o negativo
    balance = total_ingresos - total_gastos
    self.txt_balance.value = f"${balance:.2f}"
    self.txt_balance.color = "green" if balance >= 0 else "red"
    self.txt_ingresos.value = f"${total_ingresos:.2f}"
    self.txt_gastos.value = f"${total_gastos:.2f}"

    # Actualizamos la pantalla para ver los cambios
    self.page.update()

  def show_snack(self, message):
    # Mensajito rapido que sale abajo
    self.page.snack_bar = ft.SnackBar(ft.Text(message))
    self.page.snack_bar.open = True
    self.page.update()


def main(page: ft.Page):
  FinanceAppFlet(page)


# Arranca la aplicacion
if __name__ == "__main__":
  ft.app(target=main)
