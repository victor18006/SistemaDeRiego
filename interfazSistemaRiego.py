import tkinter as tk
from tkinter import ttk, messagebox
import serial
import threading
import time
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

# Aquí se configura el puerto serial a utilizar
try:
    ser = serial.Serial('COM7', 9600, timeout=1)
except:
    ser = None

# Variables para la gráfica
humedad_actual = 0
humedad_solicitada = 50
datos_humedad_actual = []
datos_humedad_solicitada = []
tiempo = []
start_time = time.time()
max_data_points = 100

def leer_serial():
    global humedad_actual, humedad_solicitada
    while True:
        if ser and ser.in_waiting:
            try:
                linea = ser.readline().decode(errors='ignore').strip()
                print(f"Dato recibido: {linea}")
                
                # Aquí procesar la humedad_actual y humedad_solicitada
                partes = linea.split()
                if len(partes) >= 2:
                    if partes[0].isdigit() and partes[1].isdigit():
                        humedad_actual = int(partes[0])
                        humedad_solicitada = int(partes[1])
                        print(f"Humedad actual: {humedad_actual}%, Solicitada: {humedad_solicitada}%")
                current_time = time.time() - start_time
                
                # Agregar nuevos datos solo si se procesaron correctamente
                datos_humedad_actual.append(humedad_actual)
                datos_humedad_solicitada.append(humedad_solicitada)
                tiempo.append(current_time)
                
                # Mantener solo los últimos puntos
                if len(datos_humedad_actual) > max_data_points:
                    datos_humedad_actual.pop(0)
                    datos_humedad_solicitada.pop(0)
                    tiempo.pop(0)
                        
            except Exception as e:
                print("Error leyendo del puerto serial:", e)
        
        # Avanzar el tiempo incluso si no hay datos nuevos
        current_time = time.time() - start_time
        if not tiempo or current_time > tiempo[-1] + 1:  # Avanzar cada segundo
            datos_humedad_actual.append(humedad_actual)
            datos_humedad_solicitada.append(humedad_solicitada)
            tiempo.append(current_time)
            
            if len(datos_humedad_actual) > max_data_points:
                datos_humedad_actual.pop(0)
                datos_humedad_solicitada.pop(0)
                tiempo.pop(0)
        
        time.sleep(0.1)

def actualizar_grafica():
    ax.clear()
    
    if tiempo:
        ax.plot(tiempo, datos_humedad_actual, label="Humedad Actual", color='blue', linewidth=2)
        ax.plot(tiempo, datos_humedad_solicitada, label="Humedad Solicitada", color='red', linestyle='--', linewidth=2)
    
    ax.set_title("Control de Humedad del Suelo", fontsize=12, fontweight='bold')
    ax.set_ylabel("Humedad (%)")
    ax.set_xlabel("Tiempo (segundos)")
    ax.set_ylim(0, 100)
    
    # Configurar el eje X para que el tiempo avance continuamente
    current_time = time.time() - start_time
    ax.set_xlim(max(0, current_time - 30), current_time + 2)
    
    ax.legend(loc='upper right')
    ax.grid(True, alpha=0.3)
    canvas.draw()
    
    root.after(200, actualizar_grafica)

def actualizar_etiquetas():
    label_humedad_actual.config(text=f"Humedad Actual: {humedad_actual}%")
    label_humedad_solicitada.config(text=f"Humedad Solicitada: {humedad_solicitada}%")
    root.after(500, actualizar_etiquetas)

def enviar_humedad():
    global humedad_solicitada
    if ser is None:
        messagebox.showerror("Error", "No hay conexión serial")
        return
        
    try:
        nueva_humedad = int(entry_humedad.get())
        if 1 <= nueva_humedad <= 100:
            comando = f"{nueva_humedad}\n"
            ser.write(comando.encode())
            humedad_solicitada = nueva_humedad
            label_status.config(text=f"Humedad {nueva_humedad}% enviada", foreground="green")
            entry_humedad.delete(0, tk.END)
            
            # Actualizar todos los valores solicitados en el array
            for i in range(len(datos_humedad_solicitada)):
                datos_humedad_solicitada[i] = humedad_solicitada
                
        else:
            messagebox.showerror("Error", "La humedad debe estar entre 1% y 100%")
    except ValueError:
        messagebox.showerror("Error", "Ingrese un número válido")

def on_closing():
    if ser and ser.is_open:
        ser.close()
    root.destroy()

# Crear interfaz gráfica
root = tk.Tk()
root.title("Control de Riego")
root.geometry("600x600")

# Frame principal
main_frame = ttk.Frame(root, padding="10")
main_frame.pack(fill=tk.BOTH, expand=True)

# Título
ttk.Label(main_frame, text="Sistema de Control de Riego", 
          font=("Arial", 16, "bold")).pack(pady=10)

# Frame de controles
control_frame = ttk.Frame(main_frame)
control_frame.pack(fill=tk.X, pady=10)

# Campo de entrada de humedad objetivo
entry_frame = ttk.Frame(control_frame)
entry_frame.pack(fill=tk.X, pady=5)

ttk.Label(entry_frame, text="Humedad solicitada (%):", font=("Arial", 10)).pack(side=tk.LEFT)
entry_humedad = ttk.Entry(entry_frame, width=10, font=("Arial", 12))
entry_humedad.pack(side=tk.LEFT, padx=(10, 10))

btn_enviar = ttk.Button(entry_frame, text="Enviar", command=enviar_humedad)
btn_enviar.pack(side=tk.LEFT)

# Etiquetas de estado
status_frame = ttk.Frame(control_frame)
status_frame.pack(fill=tk.X, pady=5)

label_humedad_actual = ttk.Label(status_frame, text="Humedad Actual (A2): 0%", 
                                font=("Arial", 11, "bold"), foreground="blue")
label_humedad_actual.pack(side=tk.LEFT, padx=(0, 20))

label_humedad_solicitada = ttk.Label(status_frame, text="Humedad Solicitada: 50%", 
                                   font=("Arial", 11, "bold"), foreground="red")
label_humedad_solicitada.pack(side=tk.LEFT)

# Estado de conexión
label_status = ttk.Label(control_frame, text="Listo para enviar", foreground="green")
label_status.pack(pady=5)

# Crear gráfica
fig = Figure(figsize=(8, 4), dpi=100)
ax = fig.add_subplot(111)
canvas = FigureCanvasTkAgg(fig, master=main_frame)
canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, pady=10)

# Inicializar con datos vacíos pero tiempo avanzando
tiempo_inicial = time.time() - start_time
datos_humedad_actual.append(0)
datos_humedad_solicitada.append(50)
tiempo.append(tiempo_inicial)

# Configurar eventos
root.bind('<Return>', lambda event: enviar_humedad())
root.protocol("WM_DELETE_WINDOW", on_closing)

# Hilo para lectura serial
if ser:
    hilo_serial = threading.Thread(target=leer_serial, daemon=True)
    hilo_serial.start()

# Iniciar actualizaciones
actualizar_etiquetas()
actualizar_grafica()

root.mainloop()