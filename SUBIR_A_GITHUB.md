# Subir Trabot a GitHub

El repositorio local está listo. Falta crear el repo en GitHub y subir el código.

## Opción 1: Crear el repo desde la web

1. Abre: **https://github.com/new?name=Trabot**
2. Deja el nombre `Trabot` y haz clic en **Create repository**
3. En la terminal, ejecuta:

```powershell
cd C:\Users\antog\OneDrive\Desktop\dev\Trabot
git push -u origin main
```

## Opción 2: Usar GitHub CLI

Si tienes `gh` instalado:

```powershell
gh auth login
cd C:\Users\antog\OneDrive\Desktop\dev\Trabot
gh repo create Trabot --public --source=. --remote=origin --push
```

## Usuario configurado

El remote está apuntando a: `https://github.com/AnthonyGTH/Trabot.git`

Si tu usuario de GitHub es otro, cambia el remote:

```powershell
git remote set-url origin https://github.com/TU_USUARIO/Trabot.git
git push -u origin main
```
