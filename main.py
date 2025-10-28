from flask import Flask, request, render_template, redirect, url_for
from flask_mysqldb import MySQL
from flask_sqlalchemy import SQLAlchemy
from flask_admin import Admin
from flask_admin.contrib.sqla import ModelView
import xml.etree.ElementTree as ET
from sqlalchemy import text
import spacy
import re

app = Flask(__name__)

app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'abc123'
app.config['MYSQL_DB'] ='dsa'

mysql = MySQL(app)

app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql://root:abc123@localhost/dsa'
app.config['SQLALCHEMY_TRACK_MODIFICATION'] = False
app.config['SECRET_KEY'] = 'secretkey'

db = SQLAlchemy(app)
admin = Admin(app)

class User(db.Model):

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    date_of_request = db.Column(db.DateTime)
    requesting_site = db.Column(db.String(20))
    
admin.add_view(ModelView(User,db.session))

class Changes(db.Model):
    
    id = db.Column(db.Integer, primary_key=True)
    document = db.Column(db.String(20))
    type = db.Column(db.String(10))
    parameter_current = db.Column(db.String(100))
    parameter_new = db.Column(db.String(100))
    variant = db.Column(db.String(100))
    limit_current = db.Column(db.String(100))
    limit_new = db.Column(db.String(100))
    worksheet_current = db.Column(db.String(100))
    worksheet_new = db.Column(db.String(100))
    components = db.Column(db.String(200))
    reference_new = db.Column(db.String(100))
    
admin.add_view(ModelView(Changes,db.session))
count = 1

def upload_changes(summary):
    document = ""
    type = None
    parameter_current = ""
    parameter_new = ""
    variant = ""
    limit_current = ""
    limit_new = ""
    worksheet_current = ""
    worksheet_new = ""
    components = ""
    reference_new = ""
    
    nlp = spacy.load("en_core_web_sm")
    doc = nlp(summary)
    sum = summary.split()  #for reference
    
    for token in doc:
        print(token.text)
        if token.text.lower().strip() in ["update","add","remove","change"]:  #this is correct
            type = token.text.lower().strip()
            print("type is:",type)
            
        elif token.text.lower()[:5] == "spec-":   #this is correct
            document += token.text + " "
            
        elif token.text.lower() == "work":
            index = sum.index(token.text)
            list1 = sum[index:index+10]
            for i in nlp(" ".join(list1)):
                if i.tag_ in ["NN","HYPH"]:
                    document += i.text
                    
        elif token.text.lower() == "parameter":  #this is correct
            index = sum.index(token.text)
            list1 = sum[index-5:index]
            list2 = sum[index+2:min(len(sum),index+15)]
            print(list1,list2)
            for i in [" ".join(list1), " ".join(list2)]:
                sdoc = nlp(i)
                for j in sdoc:
                    print(j.tag_," ",j.text)
                    if j.tag_ in ["NN","HYPH","JJ","NNP","CC",","]:
                        parameter_current += j.text
                        if j.tag_ != "HYPH":
                            parameter_current += " "
                    else:
                        break    
                if "to" in i.split():
                    index = sum.index("to")
                    list_to = sum[index:index+5]
                    for k in nlp(" ".join(list_to)):
                        print(k.text,"\t",k.tag_)
                        if k.tag_ in ["JJ", "CD", "NNP"]:
                            parameter_new += k.text + " " 
                            
        elif token.text.lower() == "parameterlistid":
            index = sum.index(token.text)
            list1 = sum[index+1:index+4]
            for i in nlp(" ".join(list1)):
                if i.tag_ in ["NNP","JJ"]:
                    parameter_current += i.text + " "
                else:
                    break
                
        elif token.text.lower() == "reference":    #this is correct
            index = sum.index(token.text)
            list1 = sum[index+1:index+6]   
            for j in nlp(" ".join(list1)):
                if j.tag_ in ["NNP","HYPH"]:
                    reference_new += j.text    
                                   
        elif token.text.lower() == "variant":
            index = sum.index(token.text)
            if sum[index+1] == "TAMC":
                variant = " ".join(sum[index+1:])
            else:
                list1 = sum[index+1:index+15]  
                print(list1) 
                for j in nlp(" ".join(list1)):
                    if j.tag_ in ["NNP","NFP","SYM","CC","HYPH","CD","NN","LS"]:
                        variant += j.text
                        if j.tag_ != "SYM":
                                variant += " "
                    else:
                        break 
                
        elif token.text.lower() in ["limit","limits"]:
            limit = []
            sum1 = sum[max(index for index, item in enumerate(sum) if item == token.text):max(index for index, item in enumerate(sum) if item == token.text)+11]
            limit_current = " ".join(sum1[sum1.index("from")+1:sum1.index("to")])
            print("sum is: ",sum)
            if sum[sum.index("to")+1] == "Dv90":
                limit_new = " ".join(sum[sum.index("to")+1:])
            else:
                sum2 = sum1[max(0,sum1.index("to")+1):min(sum.index("to")+4,len(sum)-1)]
                for j in nlp(" ".join(sum2)):
                    if j.tag_ == "NNP":
                        limit.append(j.text)
                    else:
                        break
                limit1 = []
                [limit1.append(x) for x in limit if x not in limit1]
                limit_new = " ".join(limit1)
        
        elif re.search(r'\dCOMP', token.text.upper()) or token.text.upper == "DV" or re.search(r'\d\dN',token.text.upper()):
            index = sum.index(token.text)
            list = sum[index:index + 4]
            for i in nlp(" ".join(list)):
                print(i.text,"\t",i.tag_)
                if i.tag_ in ["NN","NNS","NNP","CD","JJ"]:
                    components += i.text+" "
                else:
                    break
                            
        elif token.text.lower() == "worksheet":
            index1 = sum.index(token.text)
            list1 = sum[index1:min(index1 + 10,len(sum))]
            list2 = list1[list1.index("from")+1:list1.index("to")]
            for i in nlp(" ".join(list2)):
                if i.tag_ in ["NNP","HYPH","NNS","NN"]:
                    worksheet_current += i.text+" "
            worksheet_new = list1[list1.index("to")+1]
            
    print("Doument is: ",document,"\n", type, parameter_current, parameter_new, variant, limit_current, limit_new, worksheet_current, worksheet_new, components, reference_new)     
    # Extract the document (assuming it's the first entity in the text)
                
    cur = mysql.connection.cursor()
                
    #for updating changes table  
    cur.execute('INSERT INTO Changes (document, type, parameter_current, parameter_new, variant, limit_current, limit_new, worksheet_current, worksheet_new, components, reference_new) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',(document, type, parameter_current, parameter_new, variant, limit_current, limit_new, worksheet_current, worksheet_new, components, reference_new))
    mysql.connection.commit() 
    
@app.route('/', methods=['GET', 'POST'])
def upload_file():
    global count
    upload_status = None 
    if request.method == 'POST':
        if 'file' not in request.files:
            return "No file part"
        
        file = request.files['file']
        
        if file.filename == '':
            return "No selected file"
        
        if file and file.filename.endswith('.xml'):

            filename = "uploaded"+str(count)+".xml"
            file.save(filename)
            count += 1
            # Process the uploaded XML file
            try:
                tree = ET.parse(filename)
                root = tree.getroot()
                print("yes")
                # Extract values from the XML
                requester_name = root.find('.//my:RequesterName', namespaces={'my': 'http://myXSD/2021-06-08T04:40:40'}).text
                request_date = root.find('.//my:RequestDate', namespaces={'my': 'http://myXSD/2021-06-08T04:40:40'}).text
                request_site = root.find('.//my:RequestingSite', namespaces={'my': 'http://myXSD/2021-06-08T04:40:40'}).text
                summary_info_element = root.find(".//my:SummaryInfo", namespaces={"my": 'http://myXSD/2021-06-08T04:40:40'})
                print(requester_name,request_date,request_site)
                # Extract the content within <my:SummaryInfo> as text
                summary_info_text = ET.tostring(summary_info_element, encoding="utf-8", method="text").decode("utf-8")

                # Print the extracted content
                print(summary_info_text)
                
                nlp = spacy.load("en_core_web_sm")
                
                doc = nlp(summary_info_text)

                # Initialize variables to store extracted information
                
                if(doc[0].tag_ == "LS"):   #for mulitple cases
                    point_list = []
                    current_point = ""

                    for token in doc:
                        if token.text.endswith(')'):
                            if current_point:
                                point_list.append(current_point.strip())
                            current_point = ""
                        else:
                            current_point += token.text + " "

                    # Append the last point to the list
                    if current_point:
                        point_list.append(current_point.strip())

                    point_list = point_list[1:]
                    for i in point_list:
                        upload_changes(i)
                
                else:     #for single case
                    upload_changes(summary_info_text)
                    
                cur = mysql.connection.cursor()
                
                #for updating the users table   
                cur.execute('INSERT INTO User(name, date_of_request, requesting_site) VALUES (%s,%s,%s)',(requester_name, request_date, request_site))
                mysql.connection.commit()
                upload_status = True  
                return redirect(url_for('file_upload_status', status=upload_status))       
            except ET.ParseError:
                upload_status = False
        else:
            upload_status = False
    
    return render_template('upload.html', upload_status=upload_status)


@app.route('/status', methods=['GET'])
def file_upload_status():
    upload_status = request.args.get('status', False)
    return render_template('status.html', upload_status=upload_status)

if __name__ == '__main__':
    app.run(debug=True)
