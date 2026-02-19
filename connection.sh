echo "# lol_analyse" >> README.md
git init
git add README.md
git commit -m "first commit"
git branch -M main
git remote add origin https://github.com/kashuuma/lol_analyse.git
git push -u origin main

git add .
git commit -m ""
git push origin main

ssh-add ./fichier